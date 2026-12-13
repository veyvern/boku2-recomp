
#include "runtime/gs/gs_cpu_backend.h"
#include <array>
#include <cstdio>
#include <cstring>
#include <vector>

int main()
{
    std::vector<uint8_t> vram(4u * 1024u * 1024u);
    GSCpuBackend backend;
    backend.SetRasterThreads(1);
    backend.SetAsync(false);
    backend.Initialize(vram.data(), static_cast<uint32_t>(vram.size()));
    GSTransferCommand transfer{};
    transfer.bitbltbuf.dbp = 16383;
    transfer.bitbltbuf.dbw = 2;
    transfer.bitbltbuf.dpsm = GS_PSM_CT32;
    transfer.trxpos.dsax = 62;
    transfer.trxpos.dsay = 31;
    transfer.trxreg.rrw = 5;
    transfer.trxreg.rrh = 3;
    transfer.direction = 0;
    const std::array<uint32_t, 15> pixels{
        0xabcdef00,0xabcdef01,0xabcdef02,0xabcdef03,0xabcdef04,
        0xabcdef05,0xabcdef06,0xabcdef07,0xabcdef08,0xabcdef09,
        0xabcdef10,0xabcdef11,0xabcdef12,0xabcdef13,0xabcdef14,
    };
    std::array<uint8_t, 68> bytes{};
    std::memcpy(bytes.data(), pixels.data(), sizeof(pixels));
    for (bool fragmented : {false, true})
    {
        backend.BeginTransfer(transfer);
        if (fragmented)
        {
            backend.UploadImage(bytes.data(), 1);
            if (backend.GetTransferSnapshot().copiedPixels != 0) return 1;
            backend.UploadImage(bytes.data()+1, 11);
            if (backend.GetTransferSnapshot().copiedPixels != 3) return 2;
            backend.UploadImage(bytes.data()+12, 17);
            if (backend.GetTransferSnapshot().copiedPixels != 7) return 3;
            backend.UploadImage(bytes.data()+29, static_cast<uint32_t>(bytes.size()-29));
        }
        else
        {
            backend.UploadImage(bytes.data(), static_cast<uint32_t>(bytes.size()));
        }
        const auto status = backend.GetTransferSnapshot();
        if (status.direction != 3 || status.totalPixels != 0 || status.copiedPixels != pixels.size()) return 4;
        for(unsigned i=0;i<pixels.size();++i)
            if(backend.ReadVram(transfer.bitbltbuf.dpsm,16383,2,62+i%5,31+i/5)!=pixels[i]) return 5;
    }
    std::puts("Linear and fragmented CT32 uploads matched all swizzled pixels and transfer status");
}
