# References for native Windows bring-up

These are source comparisons. None of the external ports was built or tested with this title.

| Reference | Finding and use for this port |
| --- | --- |
| [HilltopWorks / BokuNoNatsuyasumi2](https://github.com/HilltopWorks/BokuNoNatsuyasumi2/blob/b1b48080170dceed7399ec290808e0a866da4992/UNPACK.py#L270-L350) | The same game's translation tooling reads the 2,048-byte-sector offsets and file lengths from `BOKU2.IDX` and extracts entries from `BOKU2.IMG`. This is the first comparison when archive reads or asset extraction fail. Verify offsets against the pinned local ISO before relying on its constants. |
| [Fukami / Ridge Racer V](https://github.com/danisandoval/fukami/tree/2ecb2810ddb742245b17fd54500bcf07d1fe6760) | Its [SIF bind stub](https://github.com/danisandoval/fukami/blob/2ecb2810ddb742245b17fd54500bcf07d1fe6760/third_party/ps2recomp/ps2xRuntime/src/lib/Kernel/Stubs/SIF.cpp#L369-L374) delegates to the runtime syscall. Compare it if the blocked service is already implemented and only the guest call path differs. This source does not establish that it handles our title's raw startup packets. |
| [Waffle565 / God of War](https://github.com/Waffle565/God-Of-War-Native-Port/tree/7d15a2aa6bf00eb30783c77df83b938c6d4cb923) | Its runtime fork includes native IOP and VU1 paths, but its [generic IOP transfer notification](https://github.com/Waffle565/God-Of-War-Native-Port/blob/7d15a2aa6bf00eb30783c77df83b938c6d4cb923/ps2xIOP/src/emulator/services/iop_rpc.cpp#L372-L379) is still a no-op. Inspect a specific service or module if needed rather than swapping runtimes to fix the current bind. |
| [OpenGOAL graphics notes](https://opengoal.dev/docs/porting-info/graphics) | The Jak port captures the DMA chain before handing it to its renderer, which gives it a replayable debugging artifact. Once this title reaches graphics DMA, compare a bounded reference and native capture at the first differing chain or frame. |

For the current [startup blocker](native-startup.md#native-sif-startup-fix), identify the requested service before comparing implementations. Use [PS2SDK's SIF implementation](https://github.com/ps2dev/ps2sdk/tree/master/iop/system/sifcmd/src) to understand the protocol and the local PCSX2 reference to confirm this title's observed behavior.
