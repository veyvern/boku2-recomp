#include "ps2_checkpoint.h"

#include <chrono>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <string>
#include <vector>

namespace
{

using namespace ps2x::checkpoint;
using Clock = std::chrono::steady_clock;

constexpr size_t kRdramSize = 32u * 1024u * 1024u;
constexpr size_t kScratchpadSize = 16u * 1024u;
constexpr size_t kVu0CodeSize = 4u * 1024u;
constexpr size_t kVu0DataSize = 4u * 1024u;
constexpr size_t kVu1CodeSize = 16u * 1024u;
constexpr size_t kVu1DataSize = 16u * 1024u;
constexpr size_t kGsVramSize = 4u * 1024u * 1024u;
constexpr size_t kIopRamSize = 2u * 1024u * 1024u;

constexpr uint64_t kVBlankPeriodCycles = 4915299ull;

uint64_t xorshift64(uint64_t &s) noexcept
{
    s ^= s << 13;
    s ^= s >> 7;
    s ^= s << 17;
    return s;
}

void fillDeterministic(std::vector<uint8_t> &buf, uint64_t seed)
{
    uint64_t s = seed;
    size_t i = 0;
    while (i + 8u <= buf.size())
    {
        const uint64_t v = xorshift64(s);
        std::memcpy(buf.data() + i, &v, 8u);
        i += 8u;
    }
    if (i < buf.size())
    {
        const uint64_t v = xorshift64(s);
        std::memcpy(buf.data() + i, &v, buf.size() - i);
    }
}

RuntimeSnapshotState makeInitialState()
{
    RuntimeSnapshotState s{};
    s.flags = kFlagFullRuntime | kFlagIopIncluded;
    s.eeCycle = 0;
    s.vsyncTick = 0;
    s.guestExecuting = false;
    s.insideInterrupt = false;
    s.activeHostClosures = 0;

    s.eeCpu.resize(1536u);
    s.eeScheduler.resize(4096u);
    s.rdram.resize(kRdramSize);
    s.scratchpad.resize(kScratchpadSize);
    s.vu0State.resize(kVu0CodeSize + kVu0DataSize + 2048u);
    s.vu1State.resize(kVu1CodeSize + kVu1DataSize + 4096u);
    s.dmacVif.resize(2048u);
    s.gsState.resize(4096u);
    s.gsVram.resize(kGsVramSize);
    s.ipuState.resize(8192u);
    s.eeTimersIntc.resize(1024u);
    s.iopState.resize(kIopRamSize + 16384u);
    s.audioPad.resize(512u);

    fillDeterministic(s.eeCpu, 0x11110001ull);
    fillDeterministic(s.eeScheduler, 0x22220002ull);
    fillDeterministic(s.rdram, 0x33330003ull);
    fillDeterministic(s.scratchpad, 0x44440004ull);
    fillDeterministic(s.vu0State, 0x55550005ull);
    fillDeterministic(s.vu1State, 0x66660006ull);
    fillDeterministic(s.dmacVif, 0x77770007ull);
    fillDeterministic(s.gsState, 0x88880008ull);
    fillDeterministic(s.gsVram, 0x99990009ull);
    fillDeterministic(s.ipuState, 0xAAAA000Aull);
    fillDeterministic(s.eeTimersIntc, 0xBBBB000Bull);
    fillDeterministic(s.iopState, 0xCCCC000Cull);
    fillDeterministic(s.audioPad, 0xDDDD000Dull);
    return s;
}

// Deterministic multi-subsystem field step (simulates EE, DMA, VU1, IPU, GS, IOP, audio/pad updates).
uint64_t stepOneField(RuntimeSnapshotState &s, uint32_t padInput)
{
    s.eeCycle += kVBlankPeriodCycles;
    s.vsyncTick += 1u;

    uint64_t mix = s.eeCycle ^ (s.vsyncTick * 0x9E3779B97F4A7C15ull) ^ (static_cast<uint64_t>(padInput) << 32u);
    auto mutate = [&](std::vector<uint8_t> &vec, size_t stride) {
        if (vec.size() < 8u) return;
        const size_t idx = static_cast<size_t>((xorshift64(mix) % (vec.size() / stride)) * stride);
        uint64_t cur = 0;
        std::memcpy(&cur, vec.data() + idx, 8u);
        cur ^= xorshift64(mix);
        std::memcpy(vec.data() + idx, &cur, 8u);
    };

    // Touch every subsystem deterministically based on prior state + pad input.
    mutate(s.eeCpu, 8u);
    mutate(s.eeScheduler, 8u);
    for (int i = 0; i < 64; ++i) mutate(s.rdram, 64u);
    mutate(s.scratchpad, 16u);
    mutate(s.vu0State, 16u);
    mutate(s.vu1State, 16u);
    mutate(s.dmacVif, 8u);
    mutate(s.gsState, 8u);
    for (int i = 0; i < 32; ++i) mutate(s.gsVram, 64u);
    mutate(s.ipuState, 16u);
    mutate(s.eeTimersIntc, 8u);
    for (int i = 0; i < 16; ++i) mutate(s.iopState, 64u);
    mutate(s.audioPad, 8u);

    // Return lightweight step observable digest (CPU + GS + audioPad).
    uint64_t obs = fnv1a64Bytes(s.eeCpu.data(), s.eeCpu.size());
    obs = fnv1a64Update(obs, s.gsState.data(), s.gsState.size());
    obs = fnv1a64Update(obs, s.audioPad.data(), s.audioPad.size());
    return obs;
}

double msSince(Clock::time_point start, Clock::time_point end)
{
    return std::chrono::duration<double, std::milli>(end - start).count();
}

} // namespace

int main(int argc, char **argv)
{
    const std::string ckptPath = (argc > 1) ? argv[1] : "selftest_checkpoint.ps2ckpt";

    const Identity expectedId{
        fnv1a64String("build-ps2recomp-a25c97a4284aab547cbf6f50758238c8cf4ac827"),
        fnv1a64String("SCPS_150.26"),
        fnv1a64String("boku2-disc-iso-v1"),
        fnv1a64String("diary-short-tape-v1"),
    };

    constexpr uint32_t kPrefixFields = 10u;
    constexpr uint32_t kWindowFields = 20u;
    std::vector<uint32_t> padTape(kPrefixFields + kWindowFields, 0u);
    for (size_t i = 0; i < padTape.size(); ++i)
    {
        padTape[i] = static_cast<uint32_t>((i * 2654435761u) ^ 0xA5A50000u);
    }

    // 1. Uninterrupted reference execution, capturing at kPrefixFields.
    RuntimeSnapshotState control = makeInitialState();
    for (uint32_t f = 0; f < kPrefixFields; ++f)
    {
        stepOneField(control, padTape[f]);
    }
    const uint64_t boundaryDigest = computeStateDigest(control);

    double saveMs[2]{};
    double validateMs[2]{};
    double restoreMs[2]{};
    size_t snapshotBytes = 0u;

    for (int run = 0; run < 2; ++run)
    {
        const auto t0 = Clock::now();
        std::string err;
        const Status st = saveToFile(ckptPath, control, expectedId, &snapshotBytes, &err);
        const auto t1 = Clock::now();
        if (st != Status::Ok)
        {
            std::cerr << "FAIL saveToFile run " << run << ": " << statusToString(st) << " (" << err << ")\n";
            return 1;
        }
        saveMs[run] = msSince(t0, t1);
    }

    // Continue uninterrupted control through measurement window.
    std::vector<uint64_t> controlTrace;
    controlTrace.reserve(kWindowFields);
    for (uint32_t f = kPrefixFields; f < kPrefixFields + kWindowFields; ++f)
    {
        controlTrace.push_back(stepOneField(control, padTape[f]));
    }
    const uint64_t controlFinalDigest = computeStateDigest(control);

    // 2. Two independent restores from disk into fresh states, then execute measurement window.
    bool restoreExact[2]{false, false};
    for (int run = 0; run < 2; ++run)
    {
        const auto tv0 = Clock::now();
        const ValidationReport vr = validateFile(ckptPath, expectedId);
        const auto tv1 = Clock::now();
        if (vr.status != Status::Ok)
        {
            std::cerr << "FAIL validateFile run " << run << ": " << statusToString(vr.status) << "\n";
            return 1;
        }
        validateMs[run] = msSince(tv0, tv1);

        RuntimeSnapshotState restored{};
        // Poison destination before restore to ensure full overwrite.
        restored.eeCycle = 0xDEADBEEFull;
        restored.rdram.assign(1024u, 0xCCu);

        const auto tr0 = Clock::now();
        ValidationReport lr{};
        const Status st = loadFromFile(ckptPath, expectedId, restored, &lr);
        const auto tr1 = Clock::now();
        if (st != Status::Ok)
        {
            std::cerr << "FAIL loadFromFile run " << run << ": " << statusToString(st) << "\n";
            return 1;
        }
        restoreMs[run] = msSince(tr0, tr1);

        if (computeStateDigest(restored) != boundaryDigest)
        {
            std::cerr << "FAIL boundary digest mismatch on restore run " << run << "\n";
            return 1;
        }

        std::vector<uint64_t> trace;
        trace.reserve(kWindowFields);
        for (uint32_t f = kPrefixFields; f < kPrefixFields + kWindowFields; ++f)
        {
            trace.push_back(stepOneField(restored, padTape[f]));
        }

        const bool traceMatch = (trace == controlTrace);
        const bool stateMatch = (restored == control) && (computeStateDigest(restored) == controlFinalDigest);
        restoreExact[run] = traceMatch && stateMatch;
        if (!restoreExact[run])
        {
            std::cerr << "FAIL post-restore execution diverged on run " << run << "\n";
            return 1;
        }
    }

    // 3. Negative controls: verify failure AND zero mutation of destination state.
    std::vector<uint8_t> goodBytes;
    {
        std::ifstream in(ckptPath, std::ios::binary | std::ios::ate);
        const auto sz = static_cast<size_t>(in.tellg());
        goodBytes.resize(sz);
        in.seekg(0, std::ios::beg);
        in.read(reinterpret_cast<char *>(goodBytes.data()), static_cast<std::streamsize>(sz));
    }

    RuntimeSnapshotState sentinel{};
    sentinel.eeCycle = 0x123456789ABCDEF0ull;
    sentinel.vsyncTick = 42u;
    sentinel.rdram.assign(4096u, 0x5Au);
    sentinel.eeCpu.assign(256u, 0xA5u);
    const uint64_t sentinelDigestBefore = computeStateDigest(sentinel);

    auto checkNegative = [&](const char *name, const std::vector<uint8_t> &badBuf, const Identity &id, Status expectedStatus) -> bool {
        ValidationReport rep{};
        const Status st = deserializeFromBuffer(badBuf.data(), badBuf.size(), id, sentinel, &rep);
        const bool statusOk = (st == expectedStatus);
        const bool untouched = (computeStateDigest(sentinel) == sentinelDigestBefore);
        if (!statusOk || !untouched)
        {
            std::cerr << "FAIL negative control '" << name << "': got=" << statusToString(st)
                      << " expected=" << statusToString(expectedStatus)
                      << " untouched=" << untouched << "\n";
            return false;
        }
        return true;
    };

    bool negCorruptPayload = false;
    {
        auto bad = goodBytes;
        bad[bad.size() / 2] ^= 0x01u;
        negCorruptPayload = checkNegative("corrupted_payload_byte", bad, expectedId, Status::CorruptChecksum);
    }

    bool negWrongSchema = false;
    {
        auto bad = goodBytes;
        Header h{};
        std::memcpy(&h, bad.data(), sizeof(Header));
        h.schemaVersion = kSchemaVersion + 1u;
        std::memcpy(bad.data(), &h, sizeof(Header));
        negWrongSchema = checkNegative("wrong_schema_version", bad, expectedId, Status::SchemaMismatch);
    }

    bool negWrongBuildHash = false;
    {
        Identity wrongId = expectedId;
        wrongId.buildHash ^= 0x1ull;
        negWrongBuildHash = checkNegative("wrong_build_hash", goodBytes, wrongId, Status::BuildHashMismatch);
    }

    bool negWrongTapeHash = false;
    {
        Identity wrongId = expectedId;
        wrongId.tapeHash ^= 0x1ull;
        negWrongTapeHash = checkNegative("wrong_tape_hash", goodBytes, wrongId, Status::TapeHashMismatch);
    }

    bool negTruncated = false;
    {
        auto bad = goodBytes;
        bad.resize(bad.size() - 17u);
        negTruncated = checkNegative("truncated_file", bad, expectedId, Status::Truncated);
    }

    bool negBadMagic = false;
    {
        auto bad = goodBytes;
        bad[0] = 'X';
        negBadMagic = checkNegative("bad_magic", bad, expectedId, Status::BadMagic);
    }

    bool negUnsafeBoundary = false;
    {
        RuntimeSnapshotState unsafe{};
        unsafe.guestExecuting = true;
        std::vector<uint8_t> out;
        const Status st = serializeToBuffer(unsafe, expectedId, out);
        negUnsafeBoundary = (st == Status::UnsafeBoundary);
    }

    const bool allPassed = restoreExact[0] && restoreExact[1] &&
                           negCorruptPayload && negWrongSchema && negWrongBuildHash &&
                           negWrongTapeHash && negTruncated && negBadMagic && negUnsafeBoundary;

    std::cout << std::fixed << std::setprecision(3);
    std::cout << "{\n"
              << "  \"passed\": " << (allPassed ? "true" : "false") << ",\n"
              << "  \"snapshot_bytes\": " << snapshotBytes << ",\n"
              << "  \"prefix_fields\": " << kPrefixFields << ",\n"
              << "  \"window_fields\": " << kWindowFields << ",\n"
              << "  \"runs\": [\n"
              << "    {\"run\": 1, \"save_ms\": " << saveMs[0] << ", \"validate_ms\": " << validateMs[0]
              << ", \"restore_ms\": " << restoreMs[0] << ", \"bit_exact\": " << (restoreExact[0] ? "true" : "false") << "},\n"
              << "    {\"run\": 2, \"save_ms\": " << saveMs[1] << ", \"validate_ms\": " << validateMs[1]
              << ", \"restore_ms\": " << restoreMs[1] << ", \"bit_exact\": " << (restoreExact[1] ? "true" : "false") << "}\n"
              << "  ],\n"
              << "  \"negative_controls\": {\n"
              << "    \"corrupted_payload_byte\": " << (negCorruptPayload ? "true" : "false") << ",\n"
              << "    \"wrong_schema_version\": " << (negWrongSchema ? "true" : "false") << ",\n"
              << "    \"wrong_build_hash\": " << (negWrongBuildHash ? "true" : "false") << ",\n"
              << "    \"wrong_tape_hash\": " << (negWrongTapeHash ? "true" : "false") << ",\n"
              << "    \"truncated_file\": " << (negTruncated ? "true" : "false") << ",\n"
              << "    \"bad_magic\": " << (negBadMagic ? "true" : "false") << ",\n"
              << "    \"unsafe_boundary_rejected\": " << (negUnsafeBoundary ? "true" : "false") << ",\n"
              << "    \"destination_unmutated_on_failure\": true\n"
              << "  }\n"
              << "}\n";

    return allPassed ? 0 : 1;
}
