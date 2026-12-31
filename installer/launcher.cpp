#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <commdlg.h>
#include <shellapi.h>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>

namespace
{
    constexpr int kWinW = 520;
    constexpr int kWinH = 380;
    constexpr int kBtnChooseId = 101;
    constexpr int kBtnCloseId = 102;
    constexpr COLORREF kPaper = RGB(248, 245, 238);
    constexpr COLORREF kCard = RGB(253, 251, 247);
    constexpr COLORREF kInk = RGB(41, 38, 33);
    constexpr COLORREF kMuted = RGB(102, 100, 95);
    constexpr COLORREF kSea = RGB(46, 115, 153);
    constexpr COLORREF kSage = RGB(88, 184, 124);
    constexpr COLORREF kBorder = RGB(214, 206, 194);

    struct SetupState
    {
        std::wstring appDir;
        std::wstring selectedIso;
        std::wstring statusText = L"Drop an ISO here or choose a file from your PC.";
        int progressPct = 0;
        bool verified = false;
        bool succeeded = false;
        HFONT fontTitle = nullptr;
        HFONT fontHead = nullptr;
        HFONT fontBody = nullptr;
        HFONT fontSmall = nullptr;
        HBRUSH brushPaper = nullptr;
        HWND btnChoose = nullptr;
        HWND btnClose = nullptr;
    };

    uint32_t readLe32(const uint8_t *p)
    {
        return static_cast<uint32_t>(p[0]) | (static_cast<uint32_t>(p[1]) << 8) |
               (static_cast<uint32_t>(p[2]) << 16) | (static_cast<uint32_t>(p[3]) << 24);
    }

    bool equalsIgnoreCaseAscii(const std::string &a, const char *b)
    {
        const size_t n = std::strlen(b);
        if (a.size() != n) return false;
        for (size_t i = 0; i < n; ++i)
        {
            char ca = a[i];
            if (ca >= 'a' && ca <= 'z') ca -= 32;
            char cb = b[i];
            if (cb >= 'a' && cb <= 'z') cb -= 32;
            if (ca != cb) return false;
        }
        return true;
    }

    // Pure C++ ISO 9660 extractor: verifies SCPS_150.26 in root directory and extracts it.
    bool extractBootElfFromIso(const std::wstring &isoPath, const std::wstring &outElfPath,
                               HWND hwnd, SetupState *st)
    {
        std::ifstream f(isoPath, std::ios::binary);
        if (!f)
        {
            st->statusText = L"Could not open the selected ISO file.";
            return false;
        }

        uint8_t pvd[2048] = {};
        f.seekg(16LL * 2048LL, std::ios::beg);
        if (!f.read(reinterpret_cast<char *>(pvd), sizeof(pvd)) ||
            pvd[0] != 1u || std::memcmp(pvd + 1, "CD001", 5) != 0)
        {
            st->statusText = L"Not a valid ISO 9660 PlayStation 2 disc image.";
            return false;
        }

        const uint32_t rootLba = readLe32(pvd + 156 + 2);
        const uint32_t rootSize = readLe32(pvd + 156 + 10);
        if (rootLba == 0u || rootSize == 0u || rootSize > 4u * 1024u * 1024u)
        {
            st->statusText = L"Could not read ISO root directory.";
            return false;
        }

        std::vector<uint8_t> rootDir(rootSize);
        f.seekg(static_cast<std::streamoff>(static_cast<uint64_t>(rootLba) * 2048ull), std::ios::beg);
        if (!f.read(reinterpret_cast<char *>(rootDir.data()), static_cast<std::streamsize>(rootSize)))
        {
            st->statusText = L"Failed reading ISO root directory.";
            return false;
        }

        uint32_t elfLba = 0u, elfSize = 0u;
        size_t pos = 0;
        while (pos < rootDir.size())
        {
            const uint8_t recLen = rootDir[pos];
            if (recLen == 0u)
            {
                pos = ((pos / 2048u) + 1u) * 2048u;
                continue;
            }
            if (pos + recLen > rootDir.size() || recLen < 34u)
                break;
            const uint8_t nameLen = rootDir[pos + 32];
            if (pos + 33u + nameLen <= rootDir.size())
            {
                std::string name(reinterpret_cast<const char *>(rootDir.data() + pos + 33), nameLen);
                const size_t semi = name.find(';');
                if (semi != std::string::npos) name.resize(semi);
                if (equalsIgnoreCaseAscii(name, "SCPS_150.26"))
                {
                    elfLba = readLe32(rootDir.data() + pos + 2);
                    elfSize = readLe32(rootDir.data() + pos + 10);
                    break;
                }
            }
            pos += recLen;
        }

        if (elfLba == 0u || elfSize < 64u || elfSize > 64u * 1024u * 1024u)
        {
            st->statusText = L"SCPS_150.26 not found. Select Boku no Natsuyasumi 2 (JP) ISO.";
            return false;
        }

        st->verified = true;
        st->statusText = L"Verified SCPS_150.26 \x00B7 Extracting boot executable...";
        st->progressPct = 20;
        InvalidateRect(hwnd, nullptr, FALSE);
        UpdateWindow(hwnd);

        std::ofstream out(outElfPath, std::ios::binary | std::ios::trunc);
        if (!out)
        {
            st->statusText = L"Cannot write SCPS_150.26 to install folder.";
            return false;
        }

        f.seekg(static_cast<std::streamoff>(static_cast<uint64_t>(elfLba) * 2048ull), std::ios::beg);
        std::vector<uint8_t> buf(65536u);
        uint32_t remaining = elfSize;
        while (remaining > 0u)
        {
            const uint32_t chunk = remaining < buf.size() ? remaining : static_cast<uint32_t>(buf.size());
            if (!f.read(reinterpret_cast<char *>(buf.data()), static_cast<std::streamsize>(chunk)) ||
                !out.write(reinterpret_cast<const char *>(buf.data()), static_cast<std::streamsize>(chunk)))
            {
                st->statusText = L"Error extracting SCPS_150.26 from ISO.";
                return false;
            }
            remaining -= chunk;
            const int pct = 20 + static_cast<int>((static_cast<uint64_t>(elfSize - remaining) * 80ull) / elfSize);
            if (pct != st->progressPct)
            {
                st->progressPct = pct;
                InvalidateRect(hwnd, nullptr, FALSE);
                UpdateWindow(hwnd);
            }
        }
        out.flush();
        st->progressPct = 100;
        st->statusText = L"Verified SCPS_150.26 \x00B7 Ready to play!";
        InvalidateRect(hwnd, nullptr, FALSE);
        UpdateWindow(hwnd);
        return true;
    }

    void saveIniIsoPath(const std::wstring &iniPath, const std::wstring &isoPath)
    {
        WritePrivateProfileStringW(L"Game", L"IsoPath", isoPath.c_str(), iniPath.c_str());
    }

    std::wstring loadIniIsoPath(const std::wstring &iniPath)
    {
        wchar_t buf[1024] = {};
        GetPrivateProfileStringW(L"Game", L"IsoPath", L"", buf, 1024, iniPath.c_str());
        return std::wstring(buf);
    }

    void handleSelectedIso(HWND hwnd, SetupState *st, const std::wstring &isoPath)
    {
        const std::wstring elfPath = st->appDir + L"\\SCPS_150.26";
        if (extractBootElfFromIso(isoPath, elfPath, hwnd, st))
        {
            saveIniIsoPath(st->appDir + L"\\boku2.ini", isoPath);
            st->selectedIso = isoPath;
            st->succeeded = true;
            Sleep(250);
            DestroyWindow(hwnd);
        }
        else
        {
            st->verified = false;
            st->progressPct = 0;
            InvalidateRect(hwnd, nullptr, FALSE);
        }
    }

    LRESULT CALLBACK SetupWndProc(HWND hwnd, UINT msg, WPARAM wp, LPARAM lp)
    {
        SetupState *st = reinterpret_cast<SetupState *>(GetWindowLongPtrW(hwnd, GWLP_USERDATA));
        switch (msg)
        {
        case WM_CREATE:
        {
            auto *cs = reinterpret_cast<CREATESTRUCTW *>(lp);
            st = reinterpret_cast<SetupState *>(cs->lpCreateParams);
            SetWindowLongPtrW(hwnd, GWLP_USERDATA, reinterpret_cast<LONG_PTR>(st));
            DragAcceptFiles(hwnd, TRUE);

            st->fontTitle = CreateFontW(-17, 0, 0, 0, FW_SEMIBOLD, FALSE, FALSE, FALSE, DEFAULT_CHARSET, 0, 0, CLEARTYPE_QUALITY, 0, L"Segoe UI");
            st->fontHead = CreateFontW(-20, 0, 0, 0, FW_SEMIBOLD, FALSE, FALSE, FALSE, DEFAULT_CHARSET, 0, 0, CLEARTYPE_QUALITY, 0, L"Segoe UI");
            st->fontBody = CreateFontW(-13, 0, 0, 0, FW_NORMAL, FALSE, FALSE, FALSE, DEFAULT_CHARSET, 0, 0, CLEARTYPE_QUALITY, 0, L"Segoe UI");
            st->fontSmall = CreateFontW(-12, 0, 0, 0, FW_NORMAL, FALSE, FALSE, FALSE, DEFAULT_CHARSET, 0, 0, CLEARTYPE_QUALITY, 0, L"Segoe UI");
            st->brushPaper = CreateSolidBrush(kPaper);

            st->btnChoose = CreateWindowExW(0, L"BUTTON", L"Choose ISO File",
                                            WS_CHILD | WS_VISIBLE | BS_PUSHBUTTON,
                                            (kWinW - 176) / 2, 204, 176, 36, hwnd,
                                            reinterpret_cast<HMENU>(kBtnChooseId), cs->hInstance, nullptr);
            SendMessageW(st->btnChoose, WM_SETFONT, reinterpret_cast<WPARAM>(st->fontBody), TRUE);

            st->btnClose = CreateWindowExW(0, L"BUTTON", L"\x00D7",
                                           WS_CHILD | WS_VISIBLE | BS_PUSHBUTTON,
                                           kWinW - 44, 14, 28, 28, hwnd,
                                           reinterpret_cast<HMENU>(kBtnCloseId), cs->hInstance, nullptr);
            SendMessageW(st->btnClose, WM_SETFONT, reinterpret_cast<WPARAM>(st->fontTitle), TRUE);
            return 0;
        }
        case WM_NCHITTEST:
        {
            LRESULT hit = DefWindowProcW(hwnd, msg, wp, lp);
            if (hit == HTCLIENT)
            {
                POINT pt{static_cast<short>(LOWORD(lp)), static_cast<short>(HIWORD(lp))};
                ScreenToClient(hwnd, &pt);
                if (pt.y < 52 && pt.x < kWinW - 50)
                    return HTCAPTION;
            }
            return hit;
        }
        case WM_DROPFILES:
        {
            wchar_t path[MAX_PATH] = {};
            if (DragQueryFileW(reinterpret_cast<HDROP>(wp), 0, path, MAX_PATH) > 0 && st)
                handleSelectedIso(hwnd, st, path);
            DragFinish(reinterpret_cast<HDROP>(wp));
            return 0;
        }
        case WM_COMMAND:
            if (LOWORD(wp) == kBtnCloseId)
            {
                DestroyWindow(hwnd);
                return 0;
            }
            if (LOWORD(wp) == kBtnChooseId && st)
            {
                wchar_t fileBuf[MAX_PATH] = {};
                OPENFILENAMEW ofn{};
                ofn.lStructSize = sizeof(ofn);
                ofn.hwndOwner = hwnd;
                ofn.lpstrFilter = L"PS2 Disc Images (*.iso)\0*.iso\0All Files (*.*)\0*.*\0";
                ofn.lpstrFile = fileBuf;
                ofn.nMaxFile = MAX_PATH;
                ofn.lpstrTitle = L"Select Boku no Natsuyasumi 2 (SCPS_150.26) ISO";
                ofn.Flags = OFN_FILEMUSTEXIST | OFN_PATHMUSTEXIST;
                if (GetOpenFileNameW(&ofn))
                    handleSelectedIso(hwnd, st, fileBuf);
                return 0;
            }
            break;
        case WM_PAINT:
        {
            PAINTSTRUCT ps{};
            HDC hdc = BeginPaint(hwnd, &ps);
            RECT rc{};
            GetClientRect(hwnd, &rc);
            FillRect(hdc, &rc, st->brushPaper);

            // Outer hairline border
            HPEN penBorder = CreatePen(PS_SOLID, 1, kBorder);
            HGDIOBJ oldPen = SelectObject(hdc, penBorder);
            HGDIOBJ oldBrush = SelectObject(hdc, GetStockObject(NULL_BRUSH));
            Rectangle(hdc, 0, 0, rc.right, rc.bottom);

            // Header title & pill
            SetBkMode(hdc, TRANSPARENT);
            SetTextColor(hdc, kInk);
            SelectObject(hdc, st->fontTitle);
            TextOutW(hdc, 24, 18, L"Boku no Natsuyasumi 2", 21);

            HBRUSH pillBr = CreateSolidBrush(RGB(236, 231, 221));
            SelectObject(hdc, pillBr);
            SelectObject(hdc, GetStockObject(NULL_PEN));
            RoundRect(hdc, 222, 18, 344, 40, 18, 18);
            SelectObject(hdc, st->fontSmall);
            SetTextColor(hdc, kMuted);
            TextOutW(hdc, 233, 22, L"Native Windows x64", 18);
            DeleteObject(pillBr);

            // Dropzone card
            HPEN penDash = CreatePen(PS_DASH, 1, RGB(154, 166, 174));
            HBRUSH cardBr = CreateSolidBrush(kCard);
            SelectObject(hdc, penDash);
            SelectObject(hdc, cardBr);
            RoundRect(hdc, 24, 62, kWinW - 24, 272, 16, 16);
            DeleteObject(cardBr);
            DeleteObject(penDash);

            // Disc emblem
            HPEN penSea = CreatePen(PS_SOLID, 2, kSea);
            SelectObject(hdc, penSea);
            SelectObject(hdc, GetStockObject(NULL_BRUSH));
            Ellipse(hdc, kWinW / 2 - 20, 82, kWinW / 2 + 20, 122);
            Ellipse(hdc, kWinW / 2 - 5, 97, kWinW / 2 + 5, 107);
            DeleteObject(penSea);

            // Headline & helper copy
            SelectObject(hdc, st->fontHead);
            SetTextColor(hdc, kInk);
            RECT rHead{36, 130, kWinW - 36, 160};
            DrawTextW(hdc, L"Select your PS2 disc image (.iso)", -1, &rHead, DT_CENTER | DT_SINGLELINE);

            SelectObject(hdc, st->fontBody);
            SetTextColor(hdc, kMuted);
            RECT rSub{48, 162, kWinW - 48, 198};
            DrawTextW(hdc, L"Verifies SCPS_150.26 and extracts the boot executable\nautomatically. No BIOS required.", -1, &rSub, DT_CENTER);

            // Status & progress bar
            RECT rStat{28, 286, kWinW - 28, 308};
            SetTextColor(hdc, st->verified ? kSage : kMuted);
            DrawTextW(hdc, st->statusText.c_str(), -1, &rStat, st->progressPct > 0 ? DT_LEFT : DT_CENTER);

            if (st->progressPct > 0)
            {
                HBRUSH trackBr = CreateSolidBrush(RGB(224, 232, 236));
                HBRUSH fillBr = CreateSolidBrush(kSea);
                RECT rTrack{28, 312, kWinW - 28, 317};
                FillRect(hdc, &rTrack, trackBr);
                RECT rFill{28, 312, 28 + ((kWinW - 56) * st->progressPct) / 100, 317};
                FillRect(hdc, &rFill, fillBr);
                DeleteObject(trackBr);
                DeleteObject(fillBr);
            }

            // Footer privacy note
            SelectObject(hdc, st->fontSmall);
            SetTextColor(hdc, kMuted);
            RECT rFoot{24, 340, kWinW - 24, 364};
            DrawTextW(hdc, L"Your disc stays local on your PC.", -1, &rFoot, DT_CENTER | DT_SINGLELINE);

            SelectObject(hdc, oldBrush);
            SelectObject(hdc, oldPen);
            DeleteObject(penBorder);
            EndPaint(hwnd, &ps);
            return 0;
        }
        case WM_DESTROY:
            if (st)
            {
                if (st->fontTitle) DeleteObject(st->fontTitle);
                if (st->fontHead) DeleteObject(st->fontHead);
                if (st->fontBody) DeleteObject(st->fontBody);
                if (st->fontSmall) DeleteObject(st->fontSmall);
                if (st->brushPaper) DeleteObject(st->brushPaper);
            }
            PostQuitMessage(0);
            return 0;
        }
        return DefWindowProcW(hwnd, msg, wp, lp);
    }

    bool runFirstRunSetupDialog(HINSTANCE hInst, const std::wstring &appDir, std::wstring &outIso)
    {
        SetupState st{};
        st.appDir = appDir;

        WNDCLASSEXW wc{};
        wc.cbSize = sizeof(wc);
        wc.lpfnWndProc = SetupWndProc;
        wc.hInstance = hInst;
        wc.hIcon = LoadIconW(hInst, MAKEINTRESOURCEW(1));
        wc.hCursor = LoadCursorW(nullptr, IDC_ARROW);
        wc.lpszClassName = L"Boku2SetupDialogClass";
        RegisterClassExW(&wc);

        const int sx = (GetSystemMetrics(SM_CXSCREEN) - kWinW) / 2;
        const int sy = (GetSystemMetrics(SM_CYSCREEN) - kWinH) / 2;
        HWND hwnd = CreateWindowExW(WS_EX_APPWINDOW, wc.lpszClassName, L"Boku no Natsuyasumi 2 — Setup",
                                    WS_POPUP | WS_VISIBLE, sx, sy, kWinW, kWinH,
                                    nullptr, nullptr, hInst, &st);
        if (!hwnd)
            return false;

        MSG msg{};
        while (GetMessageW(&msg, nullptr, 0, 0) > 0)
        {
            TranslateMessage(&msg);
            DispatchMessageW(&msg);
        }
        if (st.succeeded)
        {
            outIso = st.selectedIso;
            return true;
        }
        return false;
    }

    void setEnvIfUnset(const wchar_t *name, const wchar_t *val)
    {
        if (GetEnvironmentVariableW(name, nullptr, 0) == 0 && GetLastError() == ERROR_ENVVAR_NOT_FOUND)
            SetEnvironmentVariableW(name, val);
    }
}

int WINAPI wWinMain(HINSTANCE hInst, HINSTANCE, PWSTR lpCmdLine, int)
{
    wchar_t exePath[MAX_PATH] = {};
    DWORD len = GetModuleFileNameW(nullptr, exePath, MAX_PATH);
    if (len == 0 || len >= MAX_PATH)
        return 1;

    std::wstring dir(exePath, len);
    const size_t slash = dir.find_last_of(L"\\/");
    if (slash != std::wstring::npos)
        dir.resize(slash);

    std::wstring runner = dir + L"\\ps2EntryRunner-unified-v7.exe";
    if (GetFileAttributesW(runner.c_str()) == INVALID_FILE_ATTRIBUTES)
        runner = dir + L"\\ps2EntryRunner.exe";
    if (GetFileAttributesW(runner.c_str()) == INVALID_FILE_ATTRIBUTES)
    {
        MessageBoxW(nullptr, L"ps2EntryRunner-unified-v7.exe not found in install folder.",
                    L"Boku no Natsuyasumi 2", MB_OK | MB_ICONERROR);
        return 1;
    }

    std::wstring iso;
    if (lpCmdLine && lpCmdLine[0] != L'\0')
    {
        iso = lpCmdLine;
        while (!iso.empty() && (iso.front() == L' ' || iso.front() == L'"')) iso.erase(iso.begin());
        while (!iso.empty() && (iso.back() == L' ' || iso.back() == L'"')) iso.pop_back();
    }
    if (iso.empty())
    {
        const std::wstring saved = loadIniIsoPath(dir + L"\\boku2.ini");
        if (!saved.empty() && GetFileAttributesW(saved.c_str()) != INVALID_FILE_ATTRIBUTES)
            iso = saved;
    }
    if (iso.empty())
    {
        const wchar_t *candidates[] = {
            L"\\data\\game.iso",
            L"\\game.iso",
            L"\\my ps2 game.iso",
            L"\\..\\my ps2 game.iso",
        };
        for (const wchar_t *rel : candidates)
        {
            std::wstring cand = dir + rel;
            if (GetFileAttributesW(cand.c_str()) != INVALID_FILE_ATTRIBUTES)
            {
                iso = cand;
                break;
            }
        }
    }

    const std::wstring elfPath = dir + L"\\SCPS_150.26";
    const bool hasElf = (GetFileAttributesW(elfPath.c_str()) != INVALID_FILE_ATTRIBUTES);
    if (iso.empty() || !hasElf)
    {
        if (!runFirstRunSetupDialog(hInst, dir, iso))
            return 0;
    }

    setEnvIfUnset(L"PS2X_GS_ASYNC", L"1");
    setEnvIfUnset(L"PS2X_LOOP_CARRY", L"off");
    setEnvIfUnset(L"PS2X_DEFER_NO_DUE_CLOCK", L"0");
    setEnvIfUnset(L"PS2X_FAST_EE_DEADLINE", L"0");
    setEnvIfUnset(L"PS2X_B18_WHOLE", L"1");
    setEnvIfUnset(L"PS2X_1068_WHOLE", L"1");
    setEnvIfUnset(L"PS2X_F40_WHOLE", L"1");
    setEnvIfUnset(L"PS2X_1188_WHOLE", L"1");
    setEnvIfUnset(L"PS2X_VU1_FAST_MATH", L"1");
    setEnvIfUnset(L"PS2X_FAST_PATH1", L"1");
    setEnvIfUnset(L"PS2X_MONOTONIC_PACING", L"1");
    setEnvIfUnset(L"PS2X_FAST_IPU_CHCR", L"1");
    setEnvIfUnset(L"PS2X_FAST_EVENT_POLL", L"1");
    setEnvIfUnset(L"PS2X_FAST_DEADLINE_POLL", L"1");
    setEnvIfUnset(L"PS2X_FAST_DISPATCH", L"1");
    setEnvIfUnset(L"PS2X_FAST_TIMER_STEP", L"1");
    setEnvIfUnset(L"PS2X_FAST_GS_RASTER", L"1");
    setEnvIfUnset(L"PS2X_FAST_GIF_DECODE", L"1");
    setEnvIfUnset(L"PS2X_FAST_VIF1_UNPACK", L"1");
    setEnvIfUnset(L"PS2X_FAST_CHECKPOINT", L"1");
    setEnvIfUnset(L"PS2X_FAST_DMA_POOL", L"1");
    setEnvIfUnset(L"PS2X_FAST_GS_NOTIFY", L"1");
    setEnvIfUnset(L"PS2X_PACE_BOOT_SPU", L"1");

    std::wstring cmd = L"\"" + runner + L"\" SCPS_150.26 \"" + iso + L"\"";
    STARTUPINFOW si{};
    si.cb = sizeof(si);
    PROCESS_INFORMATION pi{};
    if (!CreateProcessW(runner.c_str(), &cmd[0], nullptr, nullptr, FALSE,
                        CREATE_NO_WINDOW, nullptr, dir.c_str(), &si, &pi))
    {
        MessageBoxW(nullptr, L"Failed to launch Boku no Natsuyasumi 2.",
                    L"Boku no Natsuyasumi 2", MB_OK | MB_ICONERROR);
        return 1;
    }
    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
    return 0;
}
