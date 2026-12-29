#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <string>
#include <vector>

namespace ps2x::checkpoint
{

inline constexpr std::array<char, 8> kMagic = {'P', 'S', '2', 'C', 'H', 'K', 'P', 'T'};
inline constexpr uint32_t kSchemaVersion = 1u;

inline constexpr uint32_t kFlagFullRuntime = 1u << 0;
inline constexpr uint32_t kFlagEeSubsystemOnly = 1u << 1;
inline constexpr uint32_t kFlagIopIncluded = 1u << 2;

enum class Status : uint32_t
{
    Ok = 0,
    IoError,
    BadMagic,
    SchemaMismatch,
    HeaderSizeMismatch,
    BuildHashMismatch,
    ElfHashMismatch,
    DiscHashMismatch,
    TapeHashMismatch,
    Truncated,
    CorruptChecksum,
    InvalidSectionTable,
    UnsafeBoundary,
    UnsupportedState,
};

const char *statusToString(Status status) noexcept;

enum class SectionId : uint32_t
{
    EeCpu = 1,
    EeScheduler = 2,
    Rdram = 3,
    Scratchpad = 4,
    Vu0State = 5,
    Vu1State = 6,
    DmacVif = 7,
    GsState = 8,
    GsVram = 9,
    IpuState = 10,
    EeTimersIntc = 11,
    IopState = 12,
    AudioPad = 13,
};

struct Identity
{
    uint64_t buildHash = 0;
    uint64_t elfHash = 0;
    uint64_t discHash = 0;
    uint64_t tapeHash = 0;
};

#pragma pack(push, 1)
struct Header
{
    char magic[8];
    uint32_t schemaVersion;
    uint32_t headerSize;
    uint32_t flags;
    uint32_t sectionCount;
    uint64_t payloadBytes;
    uint64_t eeCycle;
    uint64_t vsyncTick;
    uint64_t buildHash;
    uint64_t elfHash;
    uint64_t discHash;
    uint64_t tapeHash;
    uint32_t payloadCrc32;
    uint32_t headerCrc32;
};

struct SectionEntry
{
    uint32_t id;
    uint32_t flags;
    uint64_t offset; // Offset from start of payload area.
    uint64_t size;
    uint32_t crc32;
    uint32_t reserved;
};
#pragma pack(pop)

static_assert(sizeof(Header) == 88u, "Header layout must remain fixed-size");
static_assert(sizeof(SectionEntry) == 32u, "SectionEntry layout must remain fixed-size");

// Deterministic, self-contained snapshot of all PS2 runtime subsystems at a safe VBlank boundary.
struct RuntimeSnapshotState
{
    uint32_t flags = kFlagFullRuntime | kFlagIopIncluded;
    uint64_t eeCycle = 0;
    uint64_t vsyncTick = 0;

    // Boundary safety flags (must be false/0 at capture time).
    bool guestExecuting = false;
    bool insideInterrupt = false;
    uint32_t activeHostClosures = 0;

    // Subsystem blobs (each deterministic, little-endian, host-pointer-free).
    std::vector<uint8_t> eeCpu;        // R5900Context (GPR, COP0, FPU, VU0 macro, LL/SC)
    std::vector<uint8_t> eeScheduler;  // Threads, ready queues, semas, evfs, alarms, IRQs, relative deadlines
    std::vector<uint8_t> rdram;        // 32 MiB RDRAM
    std::vector<uint8_t> scratchpad;   // 16 KiB SPR
    std::vector<uint8_t> vu0State;     // 4 KiB code + 4 KiB data + VU0 interpreter state/pipelines
    std::vector<uint8_t> vu1State;     // 16 KiB code + 16 KiB data + VU1 interpreter state/pipelines
    std::vector<uint8_t> dmacVif;      // 10 DMAC channels, VIF0/VIF1 regs, stall addr, pending queues
    std::vector<uint8_t> gsState;      // GS priv regs, GS frontend contexts/regs, GifArbiter queue
    std::vector<uint8_t> gsVram;       // 4 MiB GS VRAM
    std::vector<uint8_t> ipuState;     // Ps2Ipu regs, FIFO, DMA cursor, output queue, quant matrices
    std::vector<uint8_t> eeTimersIntc; // 4 EE timers, I/O register map, TLB entries
    std::vector<uint8_t> iopState;     // 2 MiB IOP RAM + IOP CPU/kernel/SIO2/SPU2/CDVD/IOMAN
    std::vector<uint8_t> audioPad;     // SPU2 PCM cursor, pad poll cursor, memory card cursor

    bool operator==(const RuntimeSnapshotState &other) const = default;
};

struct ValidationReport
{
    Status status = Status::Ok;
    Header header{};
    std::vector<SectionEntry> sections;
    size_t totalBytes = 0;
    std::string detail;
};

uint32_t crc32Update(uint32_t crc, const uint8_t *data, size_t size) noexcept;
uint32_t crc32Bytes(const uint8_t *data, size_t size) noexcept;
uint64_t fnv1a64Update(uint64_t hash, const uint8_t *data, size_t size) noexcept;
uint64_t fnv1a64Bytes(const uint8_t *data, size_t size) noexcept;
uint64_t fnv1a64String(const std::string &s) noexcept;

// Computes a deterministic 64-bit digest over all fields of RuntimeSnapshotState.
uint64_t computeStateDigest(const RuntimeSnapshotState &state) noexcept;

// Verifies boundary safety (no active guest C++ frames, no interrupt frame, no live host closures).
Status checkBoundarySafe(const RuntimeSnapshotState &state) noexcept;

// Serializes state into a versioned binary buffer.
Status serializeToBuffer(const RuntimeSnapshotState &state,
                         const Identity &expectedIdentity,
                         std::vector<uint8_t> &outBuffer,
                         std::string *outDetail = nullptr);

// Strict pre-mutation validation of a binary buffer (touches no destination state).
ValidationReport validateBuffer(const uint8_t *data,
                                size_t size,
                                const Identity &expectedIdentity);

// Validates completely BEFORE mutating destination. On any failure, destination is guaranteed untouched.
Status deserializeFromBuffer(const uint8_t *data,
                             size_t size,
                             const Identity &expectedIdentity,
                             RuntimeSnapshotState &destination,
                             ValidationReport *outReport = nullptr);

// File I/O wrappers (atomic write via temp file + backup rotation + atomic rename).
std::string backupPathFor(const std::string &path);

Status saveToFile(const std::string &path,
                  const RuntimeSnapshotState &state,
                  const Identity &identity,
                  size_t *outBytesWritten = nullptr,
                  std::string *outDetail = nullptr);

ValidationReport validateFile(const std::string &path,
                              const Identity &expectedIdentity);

Status loadFromFile(const std::string &path,
                    const Identity &expectedIdentity,
                    RuntimeSnapshotState &destination,
                    ValidationReport *outReport = nullptr);

// Validates primary checkpoint and falls back to backup (.bak) if primary is
// missing, truncated, or corrupted. Rejects with zero mutation of outState
// when both primary and backup are invalid.
Status recoverLatestValid(const std::string &path,
                          const Identity &expectedIdentity,
                          RuntimeSnapshotState &outState,
                          bool *outUsedBackup = nullptr,
                          ValidationReport *outReport = nullptr);

} // namespace ps2x::checkpoint
