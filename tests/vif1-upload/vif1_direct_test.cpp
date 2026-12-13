#include "runtime/ps2_memory.h"

#include <array>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <stdexcept>
#include <vector>

namespace
{
constexpr uint32_t kD1Chcr = 0x10009000u;
constexpr uint32_t kD1Tadr = 0x10009030u;
constexpr uint32_t kD1Done = 1u << 1;
constexpr uint32_t kDstat = 0x1000E010u;
constexpr uint32_t kVif1Fbrst = 0x10003C10u;
constexpr uint32_t kChainTteStart = 0x144u;
constexpr uint32_t kCnt = 1u;
constexpr uint32_t kRef = 3u;
constexpr uint32_t kEnd = 7u;
constexpr uint32_t kChain = 0x10000u;
constexpr uint32_t kImage = 0x11000u;
constexpr uint32_t kDirect = 0x50000000u;
constexpr uint32_t kDirectHl = 0x51000000u;
constexpr uint32_t kMark = 0x07002468u;

using GifPackets = std::vector<std::vector<uint8_t>>;
constexpr std::array<uint32_t, 4> kImageHeader{0x8002u, 0x08000000u, 0u, 0u};
constexpr std::array<uint32_t, 8> kPixels{
    0x00112233u, 0x50600123u, 0xfedcba98u, 0x77665544u,
    0x89abcdefu, 0x10203040u, 0x07001357u, 0x50000001u,
};
constexpr std::array<uint32_t, 8> kDraw{
    0x8001u, 0x14000000u, 1u, 0u, // REGLIST, one RGBAQ write, EOP.
    0x7f9a6132u, 0x3f800000u, 0u, 0u,
};

void require(bool condition, const char *message)
{
    if (!condition)
        throw std::runtime_error(message);
}

void tag(uint8_t *ram, uint32_t at, uint32_t id, uint32_t qwc,
         uint32_t addr, uint32_t vif0, uint32_t vif1)
{
    const std::array<uint32_t, 4> words{(id << 28) | qwc, addr, vif0, vif1};
    std::memcpy(ram + at, words.data(), sizeof(words));
}

void runChain(PS2Memory &memory, uint32_t at = kChain)
{
    require(memory.writeIORegister(kDstat, kD1Done), "could not acknowledge D1 completion");
    require(memory.writeIORegister(kD1Tadr, at), "could not write D1 TADR");
    require(memory.writeIORegister(kD1Chcr, kChainTteStart), "could not start D1 chain with TTE");
    memory.processPendingTransfers();
    require((memory.readIORegister(kDstat) & kD1Done) != 0u, "D1 completion missing");
}

void checkImage(const GifPackets &packets)
{
    std::vector<uint8_t> pixels;
    for (const auto &packet : packets)
    {
        require(packet.size() >= 16u && packet.size() % 16u == 0u, "invalid GIF packet size");
        uint64_t header = 0;
        std::memcpy(&header, packet.data(), sizeof(header));
        require(((header >> 58) & 3u) == 2u, "expected a GIF IMAGE tag");
        const size_t payloadBytes = packet.size() - 16u;
        require(payloadBytes <= (header & 0x7fffu) * 16u, "bad GIF IMAGE qword count");
        pixels.insert(pixels.end(), packet.begin() + 16, packet.end());
    }
    require(pixels.size() == sizeof(kPixels) &&
                std::memcmp(pixels.data(), kPixels.data(), sizeof(kPixels)) == 0,
            "GIF IMAGE pixel bytes differ");
}

void checkDraw(const std::vector<uint8_t> &packet)
{
    require(packet.size() == sizeof(kDraw) && std::memcmp(packet.data(), kDraw.data(), sizeof(kDraw)) == 0,
            "following DIRECT draw packet differs");
}

void writeDrawAndMark(uint8_t *ram, uint32_t at)
{
    tag(ram, at, kCnt, 2u, 0u, 0u, kDirect | 2u);
    std::memcpy(ram + at + 16u, kDraw.data(), sizeof(kDraw));
    tag(ram, at + 48u, kEnd, 0u, 0u, kMark, 0u);
}

void check(bool split, bool reset)
{
    GifPackets packets;
    PS2Memory memory;
    require(memory.initialize(), "could not initialize PS2 memory");
    memory.setGifPacketCallback([&](const uint8_t *data, uint32_t size)
                                { packets.emplace_back(data, data + size); });
    uint8_t *ram = memory.getRDRAM();

    tag(ram, kChain, split ? kEnd : kCnt, 1u, 0u, 0u, kDirect | 1u);
    std::memcpy(ram + kChain + 16u, kImageHeader.data(), sizeof(kImageHeader));
    if (!split)
    {
        tag(ram, kChain + 32u, kRef, 2u, kImage, 0u, kDirect | 2u);
        std::memcpy(ram + kImage, kPixels.data(), sizeof(kPixels));
        writeDrawAndMark(ram, kChain + 48u);
        runChain(memory);
        require(!packets.empty(), "following DIRECT draw did not arrive");
        checkDraw(packets.back());
        packets.pop_back();
        checkImage(packets);
    }
    else
    {
        runChain(memory);
        tag(ram, kChain, kEnd, 1u, 0u, 0u, kDirectHl | 2u);
        std::memcpy(ram + kChain + 16u, kPixels.data(), 16u);
        runChain(memory);
        require(memory.vif1_regs.mark == 0u, "MARK changed before DIRECTHL resumed");

        if (reset)
        {
            require(memory.writeIORegister(kVif1Fbrst, 1u), "could not reset VIF1");
            packets.clear();
            writeDrawAndMark(ram, kChain);
            runChain(memory);
            require(packets.size() == 1u, "stale DIRECTHL data appeared after reset");
            checkDraw(packets.front());
        }
        else
        {
            // The second pixel qword spans TTE and the inline DMA payload.
            tag(ram, kChain, kEnd, 1u, 0u, kPixels[4], kPixels[5]);
            const std::array<uint32_t, 4> tail{kPixels[6], kPixels[7], kMark, 0u};
            std::memcpy(ram + kChain + 16u, tail.data(), sizeof(tail));
            runChain(memory);
            checkImage(packets);
        }
    }
    require(memory.vif1_regs.mark == (kMark & 0xffffu), "following VIF1 MARK did not execute");
}

void checkLegacyRawImage()
{
    GifPackets packets;
    PS2Memory memory;
    require(memory.initialize(), "could not initialize PS2 memory");
    memory.setGifPacketCallback([&](const uint8_t *data, uint32_t size)
                                { packets.emplace_back(data, data + size); });

    std::array<uint32_t, 5> header{kDirect | 1u};
    std::memcpy(header.data() + 1, kImageHeader.data(), sizeof(kImageHeader));
    memory.processVIF1Data(reinterpret_cast<const uint8_t *>(header.data()), sizeof(header));
    memory.processVIF1Data(reinterpret_cast<const uint8_t *>(kPixels.data()), sizeof(kPixels));
    checkImage(packets);
}
}

int main()
{
    try
    {
        check(false, false);
        std::cout << "VIF1 CNT/REF IMAGE bytes, draw and MARK passed\n";
        check(true, false);
        std::cout << "VIF1 DIRECTHL across D1 submissions passed\n";
        check(true, true);
        std::cout << "VIF1 reset during DIRECTHL passed\n";
        checkLegacyRawImage();
        std::cout << "VIF1 legacy raw IMAGE continuation passed\n";
    }
    catch (const std::exception &error)
    {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
