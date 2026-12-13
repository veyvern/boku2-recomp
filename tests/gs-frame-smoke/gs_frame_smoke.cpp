#include "runtime/gs/gs_cpu_backend.h"
#include "runtime/gs/gs_frontend.h"
#include "runtime/ps2_memory.h"

#include <array>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <memory>
#include <string_view>
#include <thread>
#include <utility>
#include <vector>

#ifdef _WIN32
int showFrameWindow(const unsigned char *rgb, int width, int height, bool verify);
#endif

namespace
{
constexpr uint32_t kWidth = 64;
constexpr uint32_t kHeight = 32;
constexpr uint32_t kBackground = 0x80432A16;
constexpr uint32_t kMarker = 0x809BDB39;

constexpr uint64_t vertex(uint64_t x, uint64_t y)
{
    return (x << 4) | (y << 20);
}
}

int main(int argc, char **argv)
{
    const bool asyncFinish = argc == 2 && std::string_view(argv[1]) == "--async-finish";
    std::vector<uint8_t> vram(4u * 1024u * 1024u);
    GSRegisters regs{};
    GS gs;
    auto backend = std::make_unique<GSCpuBackend>();
    backend->SetRasterThreads(1);
    backend->SetAsync(asyncFinish);
    gs.setRasterBackend(std::move(backend));
    gs.init(vram.data(), static_cast<uint32_t>(vram.size()), asyncFinish ? &regs : nullptr);

    // Packed GIF tag with one A+D register descriptor. Both sprites are original
    // geometric test data and use CT32 at framebuffer base 0, width one page.
    using Pair = std::array<uint64_t, 2>;
    constexpr uint64_t loops = 12;
    constexpr std::array<Pair, loops + 1> packet{{
        {loops | (1ull << 15) | (1ull << 60), 0xE},
        {1ull << 16, GS_REG_FRAME_1},
        {64ull | (1ull << 32), GS_REG_ZBUF_1},
        {((kWidth - 1ull) << 16) | ((kHeight - 1ull) << 48), GS_REG_SCISSOR_1},
        {0, GS_REG_XYOFFSET_1},
        {0x30000, GS_REG_TEST_1},
        {GS_PRIM_SPRITE, GS_REG_PRIM},
        {kBackground, GS_REG_RGBAQ},
        {vertex(0, 0), GS_REG_XYZ2},
        {vertex(kWidth, kHeight), GS_REG_XYZ2},
        {kMarker, GS_REG_RGBAQ},
        {vertex(8, 6), GS_REG_XYZ2},
        {vertex(40, 24), GS_REG_XYZ2},
    }};
    gs.processGIFPacket(reinterpret_cast<const uint8_t *>(packet.data()), sizeof(packet));

    if (asyncFinish)
    {
        constexpr uint64_t finishBit = 0x2;
        gs.writeRegister(GS_REG_FINISH, 0);
        const auto deadline = std::chrono::steady_clock::now() + std::chrono::seconds(2);
        while ((regs.csr.load() & finishBit) == 0 && std::chrono::steady_clock::now() < deadline)
            std::this_thread::yield();
        if ((regs.csr.load() & finishBit) == 0)
        {
            std::cerr << "FINISH did not become visible\n";
            return 1;
        }

    }

    std::array<unsigned char, kWidth * kHeight * 3> rgb{};
    size_t component = 0;
    for (uint32_t y = 0; y < kHeight; ++y)
    {
        for (uint32_t x = 0; x < kWidth; ++x)
        {
            const uint32_t color = gs.ReadVram(GS_PSM_CT32, 0, 1, x, y);
            const uint32_t expected = (x >= 8 && x < 40 && y >= 6 && y < 24) ? kMarker : kBackground;
            if (color != expected)
            {
                std::cerr << "First framebuffer mismatch at " << x << ',' << y
                          << ": expected 0x" << std::hex << expected << ", got 0x" << color << '\n';
                return 1;
            }
            rgb[component++] = static_cast<unsigned char>(color);
            rgb[component++] = static_cast<unsigned char>(color >> 8);
            rgb[component++] = static_cast<unsigned char>(color >> 16);
        }
    }

    if (argc == 2 && !asyncFinish)
    {
        const std::string_view option = argv[1];
#ifdef _WIN32
        if (option == "--window" || option == "--window-smoke")
            return showFrameWindow(rgb.data(), kWidth, kHeight, option == "--window-smoke");
#endif
        if (option.starts_with("--"))
        {
            std::cerr << "Unrecognized or unsupported mode: " << option << '\n';
            return 1;
        }
        std::ofstream output(argv[1], std::ios::binary);
        output << "P6\n" << kWidth << ' ' << kHeight << "\n255\n";
        output.write(reinterpret_cast<const char *>(rgb.data()), static_cast<std::streamsize>(rgb.size()));
        if (!output)
        {
            std::cerr << "Could not write framebuffer capture\n";
            return 1;
        }
    }
    std::cout << "Synthetic GS frame: all " << kWidth * kHeight << " CT32 pixels matched\n";
}
