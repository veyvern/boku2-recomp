
#include "runtime/ps2_memory.h"
#include <cstdint>
#include <cstdio>

int main()
{
    constexpr uint32_t stat = 0x10003020u;
    constexpr uint32_t fifoMask = 0x1F000000u;
    PS2Memory memory;
    if (!memory.initialize()) return 1;
    const auto fifo = [&] { return memory.read32(stat) & fifoMask; };
    memory.write32(stat, 0xD5000080u);
    if (fifo() != 0x15000000u) return 2;
    memory.advanceEeTimers(0);
    memory.resetEeTimers();
    if (fifo() != 0x15000000u) return 3;
    memory.advanceEeTimers(1);
    if (memory.read32(stat) != 0xC0000080u || memory.read64(stat) != 0xC0000080u) return 4;
    memory.write8(stat + 3, 0x09u);
    if (fifo() != 0x09000000u) return 5;
    memory.write16(stat + 2, 0x0400u);
    if (fifo() != 0x04000000u) return 6;
    memory.advanceEeTimers(1);
    if (fifo() != 0) return 7;
    memory.write64(stat, 0x000000001A000200ull);
    if (fifo() != 0x1A000000u || (memory.read64(stat) & fifoMask) != 0x1A000000u) return 8;
    memory.advanceEeTimers(99);
    if (memory.read32(stat) != 0x00000200u) return 9;
    constexpr uint32_t channel = 0x1000A000u;
    memory.write32(channel + 0x10u, 0x1000u);
    memory.write32(channel + 0x20u, 2u);
    memory.write32(channel, 0x101u);
    memory.processPendingTransfers();
    if (fifo() != 0x02000000u) return 10;
    memory.advanceEeTimers(0);
    if (fifo() != 0x02000000u) return 11;
    memory.advanceEeTimers(1);
    if (fifo() != 0 || memory.read32(stat) != 0x00000200u) return 12;
    memory.write32(stat, 0x11000008u);
    if (!memory.initialize() || fifo() != 0) return 13;
    memory.advanceEeTimers(1);
    if (fifo() != 0) return 14;
    std::puts("GIF_STAT guest writes, zero cycles, timer reset, DMA publication and reinitialization matched");
}
