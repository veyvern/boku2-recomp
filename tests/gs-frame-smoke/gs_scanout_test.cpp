#include "runtime/gs/gs_cpu_backend.h"
#include "runtime/gs/ps2_gs_psmct32.h"
#include <cstdio>
#include <vector>

int main()
{
    constexpr unsigned width = 64, height = 128;
    std::vector<uint8_t> vram(4u << 20);
    for (unsigned y = 0; y < height; ++y)
        for (unsigned x = 0; x < width; ++x)
            vram[GSPSMCT32::addrPSMCT32(0, 1, x, y)] = static_cast<uint8_t>(y + 1);

    GSCpuBackend backend;
    backend.Initialize(vram.data(), static_cast<uint32_t>(vram.size()));
    backend.SetAsync(false);
    GSPresentationRequest request{};
    request.pmode = 1;
    request.dispfb1 = 1u << 9;
    request.display1 = (static_cast<uint64_t>(width - 1) << 32) | (static_cast<uint64_t>(height - 1) << 44);
    for (const uint64_t mode : {0u, 1u, 3u})
    {
        request.smode2 = mode;
        const auto frame = backend.Present(request);
        if (frame.width != width || frame.height != height || frame.pixels.size() < 640u * height * 4u)
            return 2;
        for (unsigned y = 0; y < height; ++y)
        {
            const unsigned want = mode == 3 ? y / 2 + 1 : y + 1;
            if (frame.pixels[y * 640u * 4u] != want)
            {
                std::fprintf(stderr, "mode=%llu row=%u expected=%u actual=%u\n",
                    static_cast<unsigned long long>(mode), y, want, frame.pixels[y * 640u * 4u]);
                return 1;
            }
        }
    }
    std::puts("Progressive, interlaced field and interlaced frame source rows passed");
}