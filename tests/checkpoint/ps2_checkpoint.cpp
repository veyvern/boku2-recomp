#include "ps2_checkpoint.h"

#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <utility>

namespace ps2x::checkpoint
{

namespace
{

constexpr uint64_t kFnvOffsetBasis = 14695981039346656037ull;
constexpr uint64_t kFnvPrime = 1099511628211ull;

struct Crc32Table
{
    uint32_t entries[256]{};
    constexpr Crc32Table()
    {
        for (uint32_t i = 0; i < 256u; ++i)
        {
            uint32_t c = i;
            for (int bit = 0; bit < 8; ++bit)
            {
                c = (c & 1u) ? (0xEDB88320u ^ (c >> 1u)) : (c >> 1u);
            }
            entries[i] = c;
        }
    }
};

constexpr Crc32Table kCrcTable{};

struct SectionRef
{
    SectionId id;
    const std::vector<uint8_t> *data;
};

struct MutableSectionRef
{
    SectionId id;
    std::vector<uint8_t> *data;
};

std::array<SectionRef, 13> getSections(const RuntimeSnapshotState &s) noexcept
{
    return {{
        {SectionId::EeCpu, &s.eeCpu},
        {SectionId::EeScheduler, &s.eeScheduler},
        {SectionId::Rdram, &s.rdram},
        {SectionId::Scratchpad, &s.scratchpad},
        {SectionId::Vu0State, &s.vu0State},
        {SectionId::Vu1State, &s.vu1State},
        {SectionId::DmacVif, &s.dmacVif},
        {SectionId::GsState, &s.gsState},
        {SectionId::GsVram, &s.gsVram},
        {SectionId::IpuState, &s.ipuState},
        {SectionId::EeTimersIntc, &s.eeTimersIntc},
        {SectionId::IopState, &s.iopState},
        {SectionId::AudioPad, &s.audioPad},
    }};
}

std::vector<uint8_t> *findMutableSection(RuntimeSnapshotState &s, SectionId id) noexcept
{
    switch (id)
    {
    case SectionId::EeCpu: return &s.eeCpu;
    case SectionId::EeScheduler: return &s.eeScheduler;
    case SectionId::Rdram: return &s.rdram;
    case SectionId::Scratchpad: return &s.scratchpad;
    case SectionId::Vu0State: return &s.vu0State;
    case SectionId::Vu1State: return &s.vu1State;
    case SectionId::DmacVif: return &s.dmacVif;
    case SectionId::GsState: return &s.gsState;
    case SectionId::GsVram: return &s.gsVram;
    case SectionId::IpuState: return &s.ipuState;
    case SectionId::EeTimersIntc: return &s.eeTimersIntc;
    case SectionId::IopState: return &s.iopState;
    case SectionId::AudioPad: return &s.audioPad;
    default: return nullptr;
    }
}

uint32_t computeHeaderCrc(const Header &h) noexcept
{
    // CRC over all bytes of Header preceding headerCrc32.
    return crc32Bytes(reinterpret_cast<const uint8_t *>(&h), offsetof(Header, headerCrc32));
}

bool readFileBytes(const std::string &path, std::vector<uint8_t> &out)
{
    std::ifstream in(path, std::ios::binary | std::ios::ate);
    if (!in)
        return false;
    const std::streamoff endPos = in.tellg();
    if (endPos < 0)
        return false;
    out.resize(static_cast<size_t>(endPos));
    in.seekg(0, std::ios::beg);
    if (!out.empty() && !in.read(reinterpret_cast<char *>(out.data()), static_cast<std::streamsize>(out.size())))
        return false;
    return true;
}

} // namespace

const char *statusToString(Status status) noexcept
{
    switch (status)
    {
    case Status::Ok: return "Ok";
    case Status::IoError: return "IoError";
    case Status::BadMagic: return "BadMagic";
    case Status::SchemaMismatch: return "SchemaMismatch";
    case Status::HeaderSizeMismatch: return "HeaderSizeMismatch";
    case Status::BuildHashMismatch: return "BuildHashMismatch";
    case Status::ElfHashMismatch: return "ElfHashMismatch";
    case Status::DiscHashMismatch: return "DiscHashMismatch";
    case Status::TapeHashMismatch: return "TapeHashMismatch";
    case Status::Truncated: return "Truncated";
    case Status::CorruptChecksum: return "CorruptChecksum";
    case Status::InvalidSectionTable: return "InvalidSectionTable";
    case Status::UnsafeBoundary: return "UnsafeBoundary";
    case Status::UnsupportedState: return "UnsupportedState";
    default: return "Unknown";
    }
}

uint32_t crc32Update(uint32_t crc, const uint8_t *data, size_t size) noexcept
{
    uint32_t c = ~crc;
    for (size_t i = 0; i < size; ++i)
    {
        c = kCrcTable.entries[(c ^ data[i]) & 0xFFu] ^ (c >> 8u);
    }
    return ~c;
}

uint32_t crc32Bytes(const uint8_t *data, size_t size) noexcept
{
    return crc32Update(0u, data, size);
}

uint64_t fnv1a64Update(uint64_t hash, const uint8_t *data, size_t size) noexcept
{
    for (size_t i = 0; i < size; ++i)
    {
        hash ^= static_cast<uint64_t>(data[i]);
        hash *= kFnvPrime;
    }
    return hash;
}

uint64_t fnv1a64Bytes(const uint8_t *data, size_t size) noexcept
{
    return fnv1a64Update(kFnvOffsetBasis, data, size);
}

uint64_t fnv1a64String(const std::string &s) noexcept
{
    return fnv1a64Bytes(reinterpret_cast<const uint8_t *>(s.data()), s.size());
}

uint64_t computeStateDigest(const RuntimeSnapshotState &state) noexcept
{
    uint64_t h = kFnvOffsetBasis;
    const auto mixScalar = [&](auto v) {
        h = fnv1a64Update(h, reinterpret_cast<const uint8_t *>(&v), sizeof(v));
    };
    mixScalar(state.flags);
    mixScalar(state.eeCycle);
    mixScalar(state.vsyncTick);
    for (const auto &sec : getSections(state))
    {
        const uint32_t id = static_cast<uint32_t>(sec.id);
        const uint64_t sz = static_cast<uint64_t>(sec.data->size());
        mixScalar(id);
        mixScalar(sz);
        if (!sec.data->empty())
        {
            h = fnv1a64Update(h, sec.data->data(), sec.data->size());
        }
    }
    return h;
}

Status checkBoundarySafe(const RuntimeSnapshotState &state) noexcept
{
    if (state.guestExecuting || state.insideInterrupt || state.activeHostClosures != 0u)
    {
        return Status::UnsafeBoundary;
    }
    return Status::Ok;
}

Status serializeToBuffer(const RuntimeSnapshotState &state,
                         const Identity &identity,
                         std::vector<uint8_t> &outBuffer,
                         std::string *outDetail)
{
    const Status safety = checkBoundarySafe(state);
    if (safety != Status::Ok)
    {
        if (outDetail)
            *outDetail = "boundary unsafe: guestExecuting, insideInterrupt, or activeHostClosures non-zero";
        return safety;
    }

    const auto sections = getSections(state);
    std::vector<SectionEntry> entries;
    entries.reserve(sections.size());

    uint64_t payloadOffset = 0u;
    for (const auto &sec : sections)
    {
        SectionEntry entry{};
        entry.id = static_cast<uint32_t>(sec.id);
        entry.flags = 0u;
        entry.offset = payloadOffset;
        entry.size = static_cast<uint64_t>(sec.data->size());
        entry.crc32 = sec.data->empty() ? 0u : crc32Bytes(sec.data->data(), sec.data->size());
        entry.reserved = 0u;
        entries.push_back(entry);
        payloadOffset += entry.size;
    }

    const size_t tableBytes = entries.size() * sizeof(SectionEntry);
    const size_t totalBytes = sizeof(Header) + tableBytes + static_cast<size_t>(payloadOffset);

    std::vector<uint8_t> buf(totalBytes);
    uint8_t *tableDst = buf.data() + sizeof(Header);
    std::memcpy(tableDst, entries.data(), tableBytes);

    uint8_t *payloadDst = tableDst + tableBytes;
    uint32_t payloadCrc = 0u;
    for (size_t i = 0; i < sections.size(); ++i)
    {
        const auto &vec = *sections[i].data;
        if (!vec.empty())
        {
            std::memcpy(payloadDst + entries[i].offset, vec.data(), vec.size());
            payloadCrc = crc32Update(payloadCrc, vec.data(), vec.size());
        }
    }

    // Include section table in payloadCrc so tampering with directory metadata is also caught.
    const uint32_t combinedCrc = crc32Update(crc32Bytes(tableDst, tableBytes), payloadDst, static_cast<size_t>(payloadOffset));
    (void)payloadCrc;

    Header header{};
    std::memcpy(header.magic, kMagic.data(), kMagic.size());
    header.schemaVersion = kSchemaVersion;
    header.headerSize = static_cast<uint32_t>(sizeof(Header));
    header.flags = state.flags;
    header.sectionCount = static_cast<uint32_t>(entries.size());
    header.payloadBytes = payloadOffset;
    header.eeCycle = state.eeCycle;
    header.vsyncTick = state.vsyncTick;
    header.buildHash = identity.buildHash;
    header.elfHash = identity.elfHash;
    header.discHash = identity.discHash;
    header.tapeHash = identity.tapeHash;
    header.payloadCrc32 = combinedCrc;
    header.headerCrc32 = computeHeaderCrc(header);

    std::memcpy(buf.data(), &header, sizeof(Header));
    outBuffer = std::move(buf);
    return Status::Ok;
}

ValidationReport validateBuffer(const uint8_t *data,
                                size_t size,
                                const Identity &expectedIdentity)
{
    ValidationReport report{};
    report.totalBytes = size;

    if (data == nullptr || size < sizeof(Header))
    {
        report.status = Status::Truncated;
        report.detail = "buffer smaller than checkpoint header";
        return report;
    }

    Header h{};
    std::memcpy(&h, data, sizeof(Header));
    report.header = h;

    if (std::memcmp(h.magic, kMagic.data(), kMagic.size()) != 0)
    {
        report.status = Status::BadMagic;
        report.detail = "invalid checkpoint magic";
        return report;
    }

    if (h.schemaVersion != kSchemaVersion)
    {
        report.status = Status::SchemaMismatch;
        report.detail = "incompatible schema version";
        return report;
    }

    if (h.headerSize != sizeof(Header))
    {
        report.status = Status::HeaderSizeMismatch;
        report.detail = "header size mismatch";
        return report;
    }

    if (computeHeaderCrc(h) != h.headerCrc32)
    {
        report.status = Status::CorruptChecksum;
        report.detail = "header CRC32 mismatch";
        return report;
    }

    if (h.buildHash != expectedIdentity.buildHash)
    {
        report.status = Status::BuildHashMismatch;
        report.detail = "build hash mismatch";
        return report;
    }
    if (h.elfHash != expectedIdentity.elfHash)
    {
        report.status = Status::ElfHashMismatch;
        report.detail = "ELF hash mismatch";
        return report;
    }
    if (h.discHash != expectedIdentity.discHash)
    {
        report.status = Status::DiscHashMismatch;
        report.detail = "disc hash mismatch";
        return report;
    }
    if (h.tapeHash != expectedIdentity.tapeHash)
    {
        report.status = Status::TapeHashMismatch;
        report.detail = "input tape hash mismatch";
        return report;
    }

    if (h.sectionCount == 0u || h.sectionCount > 64u)
    {
        report.status = Status::InvalidSectionTable;
        report.detail = "section count out of range";
        return report;
    }

    const uint64_t tableBytes = static_cast<uint64_t>(h.sectionCount) * sizeof(SectionEntry);
    const uint64_t expectedTotal = static_cast<uint64_t>(sizeof(Header)) + tableBytes + h.payloadBytes;
    if (static_cast<uint64_t>(size) != expectedTotal)
    {
        report.status = Status::Truncated;
        report.detail = "file size does not match header + section table + payload";
        return report;
    }

    const uint8_t *tablePtr = data + sizeof(Header);
    const uint8_t *payloadPtr = tablePtr + tableBytes;

    const uint32_t actualCombinedCrc = crc32Update(
        crc32Bytes(tablePtr, static_cast<size_t>(tableBytes)),
        payloadPtr,
        static_cast<size_t>(h.payloadBytes));
    if (actualCombinedCrc != h.payloadCrc32)
    {
        report.status = Status::CorruptChecksum;
        report.detail = "payload/table CRC32 mismatch";
        return report;
    }

    report.sections.resize(h.sectionCount);
    std::memcpy(report.sections.data(), tablePtr, static_cast<size_t>(tableBytes));

    uint64_t cursor = 0u;
    uint32_t seenMask = 0u;
    for (const auto &entry : report.sections)
    {
        if (entry.id < 1u || entry.id > 31u)
        {
            report.status = Status::InvalidSectionTable;
            report.detail = "unknown section id";
            return report;
        }
        const uint32_t bit = 1u << entry.id;
        if ((seenMask & bit) != 0u)
        {
            report.status = Status::InvalidSectionTable;
            report.detail = "duplicate section id";
            return report;
        }
        seenMask |= bit;

        if (entry.offset != cursor || entry.offset > h.payloadBytes || entry.size > (h.payloadBytes - entry.offset))
        {
            report.status = Status::InvalidSectionTable;
            report.detail = "section offset/size out of bounds or non-contiguous";
            return report;
        }
        const uint32_t secCrc = entry.size == 0u
                                    ? 0u
                                    : crc32Bytes(payloadPtr + entry.offset, static_cast<size_t>(entry.size));
        if (secCrc != entry.crc32)
        {
            report.status = Status::CorruptChecksum;
            report.detail = "per-section CRC32 mismatch";
            return report;
        }
        cursor += entry.size;
    }

    if (cursor != h.payloadBytes)
    {
        report.status = Status::InvalidSectionTable;
        report.detail = "sections do not cover full payload";
        return report;
    }

    report.status = Status::Ok;
    report.detail = "valid";
    return report;
}

Status deserializeFromBuffer(const uint8_t *data,
                             size_t size,
                             const Identity &expectedIdentity,
                             RuntimeSnapshotState &destination,
                             ValidationReport *outReport)
{
    ValidationReport report = validateBuffer(data, size, expectedIdentity);
    if (outReport)
        *outReport = report;
    if (report.status != Status::Ok)
    {
        // Pre-mutation guarantee: destination is completely untouched.
        return report.status;
    }

    // Stage into a fresh object first, then commit via move-assignment.
    RuntimeSnapshotState staged{};
    staged.flags = report.header.flags;
    staged.eeCycle = report.header.eeCycle;
    staged.vsyncTick = report.header.vsyncTick;
    staged.guestExecuting = false;
    staged.insideInterrupt = false;
    staged.activeHostClosures = 0u;

    const uint8_t *payloadPtr = data + sizeof(Header) + report.sections.size() * sizeof(SectionEntry);
    for (const auto &entry : report.sections)
    {
        std::vector<uint8_t> *target = findMutableSection(staged, static_cast<SectionId>(entry.id));
        if (!target)
        {
            if (outReport)
            {
                outReport->status = Status::UnsupportedState;
                outReport->detail = "unhandled section id during staging";
            }
            return Status::UnsupportedState;
        }
        target->resize(static_cast<size_t>(entry.size));
        if (entry.size > 0u)
        {
            std::memcpy(target->data(), payloadPtr + entry.offset, static_cast<size_t>(entry.size));
        }
    }

    destination = std::move(staged);
    return Status::Ok;
}

Status saveToFile(const std::string &path,
                  const RuntimeSnapshotState &state,
                  const Identity &identity,
                  size_t *outBytesWritten,
                  std::string *outDetail)
{
    std::vector<uint8_t> buffer;
    const Status st = serializeToBuffer(state, identity, buffer, outDetail);
    if (st != Status::Ok)
        return st;

    const std::string tmpPath = path + ".tmp";
    {
        std::ofstream out(tmpPath, std::ios::binary | std::ios::trunc);
        if (!out)
        {
            if (outDetail) *outDetail = "failed to open temp file for write";
            return Status::IoError;
        }
        out.write(reinterpret_cast<const char *>(buffer.data()), static_cast<std::streamsize>(buffer.size()));
        out.flush();
        if (!out.good())
        {
            if (outDetail) *outDetail = "write failed";
            return Status::IoError;
        }
    }

    std::error_code ec;
    std::filesystem::rename(tmpPath, path, ec);
    if (ec)
    {
        std::filesystem::remove(path, ec);
        ec.clear();
        std::filesystem::rename(tmpPath, path, ec);
        if (ec)
        {
            std::filesystem::remove(tmpPath, ec);
            if (outDetail) *outDetail = "atomic rename failed: " + ec.message();
            return Status::IoError;
        }
    }

    if (outBytesWritten)
        *outBytesWritten = buffer.size();
    return Status::Ok;
}

ValidationReport validateFile(const std::string &path,
                              const Identity &expectedIdentity)
{
    std::vector<uint8_t> bytes;
    if (!readFileBytes(path, bytes))
    {
        ValidationReport report{};
        report.status = Status::IoError;
        report.detail = "failed to read checkpoint file";
        return report;
    }
    return validateBuffer(bytes.data(), bytes.size(), expectedIdentity);
}

Status loadFromFile(const std::string &path,
                    const Identity &expectedIdentity,
                    RuntimeSnapshotState &destination,
                    ValidationReport *outReport)
{
    std::vector<uint8_t> bytes;
    if (!readFileBytes(path, bytes))
    {
        if (outReport)
        {
            outReport->status = Status::IoError;
            outReport->detail = "failed to read checkpoint file";
        }
        return Status::IoError;
    }
    return deserializeFromBuffer(bytes.data(), bytes.size(), expectedIdentity, destination, outReport);
}

} // namespace ps2x::checkpoint
