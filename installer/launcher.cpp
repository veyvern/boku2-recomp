#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <commdlg.h>
#include <dwmapi.h>
#include <objidl.h>
#include <gdiplus.h>
#include <shellapi.h>
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>

using namespace Gdiplus;

namespace
{
    constexpr int kWinW = 520;
    constexpr int kWinH = 380;

    struct SetupState
    {
        std::wstring appDir;
        std::wstring selectedIso;
        std::wstring statusText = L"Drop an ISO here or choose a file from your PC.";
        int progressPct = 0;
        bool verified = false;
        bool succeeded = false;
        bool hoverChoose = false;
        bool hoverClose = false;
        bool dragHover = false;
        bool trackingMouse = false;
        RECT rcChoose{172, 214, 348, 252};
        RECT rcClose{472, 15, 504, 47};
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

    void addRoundRect(GraphicsPath &path, float x, float y, float w, float h, float r)
    {
        const float d = r * 2.0f;
        path.AddArc(x, y, d, d, 180.0f, 90.0f);
        path.AddArc(x + w - d, y, d, d, 270.0f, 90.0f);
        path.AddArc(x + w - d, y + h - d, d, d, 0.0f, 90.0f);
        path.AddArc(x, y + h - d, d, d, 90.0f, 90.0f);
        path.CloseFigure();
    }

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
        st->statusText = L"Verified SCPS_150.26 \x00B7 Preparing game...";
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

    void paintSetupUi(HDC hdc, SetupState *st)
    {
        // Double-buffered crisp GDI+ render matching local/ui-study/Review/setup.png
        HDC memDc = CreateCompatibleDC(hdc);
        HBITMAP memBmp = CreateCompatibleBitmap(hdc, kWinW, kWinH);
        HGDIOBJ oldBmp = SelectObject(memDc, memBmp);

        Graphics g(memDc);
        g.SetSmoothingMode(SmoothingModeHighQuality);
        g.SetTextRenderingHint(TextRenderingHintClearTypeGridFit);

        const Color cPaper(255, 248, 245, 238);
        const Color cBorder(38, 71, 54, 32);
        const Color cInk(255, 41, 38, 33);
        const Color cMuted(255, 102, 100, 95);
        const Color cSea(255, 46, 115, 153);
        const Color cSeaHov(255, 37, 96, 129);
        const Color cSun(255, 216, 155, 52);
        const Color cSage(255, 88, 184, 124);

        g.Clear(cPaper);

        // Outer hairline border
        {
            GraphicsPath borderPath;
            addRoundRect(borderPath, 0.5f, 0.5f, kWinW - 1.0f, kWinH - 1.0f, 12.0f);
            Pen p(cBorder, 1.0f);
            g.DrawPath(&p, &borderPath);
        }

        // 1. Header: 32x32 coastal squircle emblem (exact match to Setup.xaml)
        {
            GraphicsPath clipPath;
            addRoundRect(clipPath, 23.0f, 15.0f, 32.0f, 32.0f, 9.0f);
            GraphicsState gs = g.Save();
            g.SetClip(&clipPath);
            SolidBrush sky(Color(255, 191, 221, 225));
            g.FillRectangle(&sky, 23, 15, 32, 32);
            SolidBrush sun(Color(255, 255, 183, 55));
            g.FillEllipse(&sun, 38.0f, 19.0f, 11.0f, 11.0f);
            SolidBrush hill(Color(255, 102, 143, 109));
            PointF hillPts[4] = {{23.0f, 27.0f}, {33.0f, 28.0f}, {41.0f, 34.0f}, {23.0f, 34.0f}};
            g.FillPolygon(&hill, hillPts, 4);
            SolidBrush sea(cSea);
            g.FillRectangle(&sea, 23.0f, 32.0f, 32.0f, 16.0f);
            Pen wave(Color(255, 255, 252, 237), 1.4f);
            g.DrawBezier(&wave, 23.0f, 36.0f, 31.0f, 38.0f, 43.0f, 34.0f, 55.0f, 35.0f);
            g.DrawBezier(&wave, 27.0f, 41.0f, 35.0f, 42.5f, 44.0f, 39.5f, 55.0f, 40.0f);
            Pen bird(Color(255, 255, 255, 236), 1.2f);
            g.DrawLine(&bird, 26.0f, 23.0f, 30.0f, 24.5f);
            g.DrawLine(&bird, 30.0f, 24.5f, 34.0f, 22.5f);
            g.Restore(gs);
        }

        FontFamily ff(L"Segoe UI");
        Font fTitle(&ff, 17.0f, FontStyleBold, UnitPixel);
        Font fPill(&ff, 11.0f, FontStyleRegular, UnitPixel);
        Font fHead(&ff, 20.0f, FontStyleBold, UnitPixel);
        Font fBody(&ff, 13.0f, FontStyleRegular, UnitPixel);
        Font fBtn(&ff, 14.0f, FontStyleBold, UnitPixel);
        Font fSmall(&ff, 12.5f, FontStyleRegular, UnitPixel);

        SolidBrush bInk(cInk);
        SolidBrush bMuted(cMuted);
        SolidBrush bWhite(Color(255, 255, 255, 255));
        SolidBrush bSea(cSea);

        // Title + measured "Native Windows x64" pill (zero overlap)
        const std::wstring titleStr = L"Boku no Natsuyasumi 2";
        RectF titleBox;
        g.MeasureString(titleStr.c_str(), -1, &fTitle, PointF(67.0f, 19.0f), &titleBox);
        g.DrawString(titleStr.c_str(), -1, &fTitle, PointF(67.0f, 19.0f), &bInk);

        const float pillX = titleBox.X + titleBox.Width + 10.0f;
        const float pillY = 21.0f;
        const float pillW = 122.0f;
        const float pillH = 20.0f;
        {
            GraphicsPath pp;
            addRoundRect(pp, pillX, pillY, pillW, pillH, 10.0f);
            SolidBrush pb(Color(20, 48, 39, 22));
            g.FillPath(&pb, &pp);
            StringFormat sf;
            sf.SetAlignment(StringAlignmentCenter);
            sf.SetLineAlignment(StringAlignmentCenter);
            g.DrawString(L"Native Windows x64", -1, &fPill, RectF(pillX, pillY, pillW, pillH), &sf, &bMuted);
        }

        // Minimal ghost Close X button
        {
            if (st->hoverClose)
            {
                SolidBrush hb(Color(24, 48, 39, 22));
                g.FillEllipse(&hb, static_cast<float>(st->rcClose.left), static_cast<float>(st->rcClose.top), 32.0f, 32.0f);
            }
            Pen xp(Color(255, 109, 104, 95), 1.6f);
            xp.SetStartCap(LineCapRound);
            xp.SetEndCap(LineCapRound);
            const float cx = st->rcClose.left + 16.0f;
            const float cy = st->rcClose.top + 16.0f;
            g.DrawLine(&xp, cx - 5.5f, cy - 5.5f, cx + 5.5f, cy + 5.5f);
            g.DrawLine(&xp, cx + 5.5f, cy - 5.5f, cx - 5.5f, cy + 5.5f);
        }

        // 2. Dashed Dropzone Card (x=23, y=63, w=474, h=216, r=12)
        {
            GraphicsPath dp;
            addRoundRect(dp, 23.0f, 63.0f, 474.0f, 216.0f, 12.0f);
            SolidBrush db(st->dragHover ? Color(235, 240, 248, 252) : Color(150, 255, 255, 255));
            g.FillPath(&db, &dp);
            Pen dpen(st->dragHover ? cSea : Color(145, 139, 166, 174), 1.2f);
            REAL dash[2] = {5.0f, 4.0f};
            dpen.SetDashPattern(dash, 2);
            g.DrawPath(&dpen, &dp);
        }

        // Disc emblem (40x40 centered at x=260, y=104)
        {
            Pen pSea(cSea, 2.0f);
            Pen pArc(cSea, 1.8f);
            Pen pSun(cSun, 1.9f);
            pArc.SetStartCap(LineCapRound);
            pArc.SetEndCap(LineCapRound);
            pSun.SetStartCap(LineCapRound);
            pSun.SetEndCap(LineCapRound);
            g.DrawEllipse(&pSea, 240.0f, 84.0f, 40.0f, 40.0f);
            g.DrawEllipse(&pSea, 255.0f, 99.0f, 10.0f, 10.0f);
            g.DrawArc(&pArc, 246.0f, 90.0f, 28.0f, 28.0f, 180.0f, 80.0f);
            g.DrawArc(&pArc, 246.0f, 90.0f, 28.0f, 28.0f, 10.0f, 80.0f);
            g.DrawArc(&pSun, 246.0f, 90.0f, 28.0f, 28.0f, 290.0f, 52.0f);
        }

        // Headline & subtext
        StringFormat sfCenter;
        sfCenter.SetAlignment(StringAlignmentCenter);
        sfCenter.SetLineAlignment(StringAlignmentCenter);
        g.DrawString(L"Select your PS2 disc image (.iso)", -1, &fHead, RectF(32.0f, 134.0f, 456.0f, 28.0f), &sfCenter, &bInk);
        g.DrawString(L"Verifies SCPS_150.26 and extracts the boot executable\nautomatically. No BIOS required.", -1, &fBody,
                     RectF(44.0f, 166.0f, 432.0f, 38.0f), &sfCenter, &bMuted);

        // Ocean-blue pill button: "Choose ISO File"
        {
            const float bx = static_cast<float>(st->rcChoose.left);
            const float by = static_cast<float>(st->rcChoose.top);
            const float bw = static_cast<float>(st->rcChoose.right - st->rcChoose.left);
            const float bh = static_cast<float>(st->rcChoose.bottom - st->rcChoose.top);
            GraphicsPath bp;
            addRoundRect(bp, bx, by, bw, bh, bh * 0.5f);
            SolidBrush bb(st->hoverChoose ? cSeaHov : cSea);
            g.FillPath(&bb, &bp);

            // Clean white disc/folder ring icon inside button
            Pen ip(Color(240, 255, 255, 255), 1.6f);
            g.DrawEllipse(&ip, bx + 22.0f, by + 11.0f, 15.0f, 15.0f);
            g.DrawString(L"Choose ISO File", -1, &fBtn, RectF(bx + 36.0f, by, bw - 44.0f, bh), &sfCenter, &bWhite);
        }

        // 3. Status / Progress Row (y=295..328)
        if (st->progressPct > 0)
        {
            // Green sage check circle
            SolidBrush sg(cSage);
            g.FillEllipse(&sg, 23.0f, 297.0f, 15.0f, 15.0f);
            Pen ck(Color(255, 255, 254, 246), 1.7f);
            ck.SetStartCap(LineCapRound);
            ck.SetEndCap(LineCapRound);
            g.DrawLine(&ck, 27.0f, 304.5f, 29.5f, 307.0f);
            g.DrawLine(&ck, 29.5f, 307.0f, 34.0f, 301.5f);

            g.DrawString(st->statusText.c_str(), -1, &fSmall, PointF(44.0f, 296.0f), &bMuted);

            const std::wstring pctStr = std::to_wstring(st->progressPct) + L"%";
            StringFormat sfRight;
            sfRight.SetAlignment(StringAlignmentFar);
            Font fPct(&ff, 12.5f, FontStyleBold, UnitPixel);
            g.DrawString(pctStr.c_str(), -1, &fPct, RectF(400.0f, 296.0f, 97.0f, 18.0f), &sfRight, &bSea);

            // Sleek 4px rounded progress track & fill
            GraphicsPath tp;
            addRoundRect(tp, 23.0f, 320.0f, 474.0f, 4.0f, 2.0f);
            SolidBrush tb(Color(28, 46, 115, 153));
            g.FillPath(&tb, &tp);

            const float fw = std::max(4.0f, (474.0f * static_cast<float>(st->progressPct)) / 100.0f);
            GraphicsPath fp;
            addRoundRect(fp, 23.0f, 320.0f, fw, 4.0f, 2.0f);
            g.FillPath(&bSea, &fp);
        }
        else
        {
            g.DrawString(st->statusText.c_str(), -1, &fSmall, RectF(23.0f, 296.0f, 474.0f, 24.0f), &sfCenter, &bMuted);
        }

        // 4. Footer: padlock icon + privacy text
        {
            const float lx = 158.0f;
            const float ly = 345.0f;
            Pen lp(Color(255, 113, 107, 98), 1.2f);
            g.DrawArc(&lp, lx + 2.5f, ly, 6.0f, 6.0f, 180.0f, 180.0f);
            GraphicsPath lockBody;
            addRoundRect(lockBody, lx + 1.0f, ly + 4.5f, 9.0f, 7.5f, 1.5f);
            g.DrawPath(&lp, &lockBody);
            g.DrawString(L"Your disc stays local on your PC.", -1, &fSmall, PointF(lx + 16.0f, ly - 1.5f), &bMuted);
        }

        BitBlt(hdc, 0, 0, kWinW, kWinH, memDc, 0, 0, SRCCOPY);
        SelectObject(memDc, oldBmp);
        DeleteObject(memBmp);
        DeleteDC(memDc);
    }

    bool ptInRect(const RECT &r, int x, int y)
    {
        return x >= r.left && x <= r.right && y >= r.top && y <= r.bottom;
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
            // Windows 11 native rounded corners + shadow; fallback rounded region for Win10
            const DWORD pref = 2; // DWMWCP_ROUND
            if (FAILED(DwmSetWindowAttribute(hwnd, 33 /*DWMWA_WINDOW_CORNER_PREFERENCE*/, &pref, sizeof(pref))))
            {
                HRGN rgn = CreateRoundRectRgn(0, 0, kWinW + 1, kWinH + 1, 24, 24);
                SetWindowRgn(hwnd, rgn, TRUE);
            }
            return 0;
        }
        case WM_NCHITTEST:
        {
            POINT pt{static_cast<short>(LOWORD(lp)), static_cast<short>(HIWORD(lp))};
            ScreenToClient(hwnd, &pt);
            if (st && !ptInRect(st->rcClose, pt.x, pt.y) && pt.y < 56)
                return HTCAPTION;
            return HTCLIENT;
        }
        case WM_MOUSEMOVE:
            if (st)
            {
                if (!st->trackingMouse)
                {
                    TRACKMOUSEEVENT tme{sizeof(tme), TME_LEAVE, hwnd, 0};
                    TrackMouseEvent(&tme);
                    st->trackingMouse = true;
                }
                const int x = static_cast<short>(LOWORD(lp));
                const int y = static_cast<short>(HIWORD(lp));
                const bool hc = ptInRect(st->rcChoose, x, y);
                const bool hx = ptInRect(st->rcClose, x, y);
                if (hc != st->hoverChoose || hx != st->hoverClose)
                {
                    st->hoverChoose = hc;
                    st->hoverClose = hx;
                    InvalidateRect(hwnd, nullptr, FALSE);
                }
                SetCursor(LoadCursorW(nullptr, (hc || hx) ? IDC_HAND : IDC_ARROW));
            }
            return 0;
        case WM_MOUSELEAVE:
            if (st)
            {
                st->trackingMouse = false;
                if (st->hoverChoose || st->hoverClose)
                {
                    st->hoverChoose = st->hoverClose = false;
                    InvalidateRect(hwnd, nullptr, FALSE);
                }
            }
            return 0;
        case WM_LBUTTONUP:
            if (st)
            {
                const int x = static_cast<short>(LOWORD(lp));
                const int y = static_cast<short>(HIWORD(lp));
                if (ptInRect(st->rcClose, x, y))
                {
                    DestroyWindow(hwnd);
                    return 0;
                }
                if (ptInRect(st->rcChoose, x, y))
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
            }
            return 0;
        case WM_DROPFILES:
        {
            wchar_t path[MAX_PATH] = {};
            if (DragQueryFileW(reinterpret_cast<HDROP>(wp), 0, path, MAX_PATH) > 0 && st)
                handleSelectedIso(hwnd, st, path);
            DragFinish(reinterpret_cast<HDROP>(wp));
            return 0;
        }
        case WM_KEYDOWN:
            if (wp == VK_ESCAPE)
            {
                DestroyWindow(hwnd);
                return 0;
            }
            break;
        case WM_ERASEBKGND:
            return 1;
        case WM_PAINT:
        {
            PAINTSTRUCT ps{};
            HDC hdc = BeginPaint(hwnd, &ps);
            if (st) paintSetupUi(hdc, st);
            EndPaint(hwnd, &ps);
            return 0;
        }
        case WM_DESTROY:
            PostQuitMessage(0);
            return 0;
        }
        return DefWindowProcW(hwnd, msg, wp, lp);
    }

    bool runFirstRunSetupDialog(HINSTANCE hInst, const std::wstring &appDir, std::wstring &outIso)
    {
        GdiplusStartupInput gdipIn;
        ULONG_PTR gdipToken = 0;
        GdiplusStartup(&gdipToken, &gdipIn, nullptr);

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
        HWND hwnd = CreateWindowExW(WS_EX_APPWINDOW, wc.lpszClassName, L"Boku no Natsuyasumi 2",
                                    WS_POPUP | WS_VISIBLE, sx, sy, kWinW, kWinH,
                                    nullptr, nullptr, hInst, &st);
        bool ok = false;
        if (hwnd)
        {
            MSG msg{};
            while (GetMessageW(&msg, nullptr, 0, 0) > 0)
            {
                TranslateMessage(&msg);
                DispatchMessageW(&msg);
            }
            if (st.succeeded)
            {
                outIso = st.selectedIso;
                ok = true;
            }
        }
        GdiplusShutdown(gdipToken);
        return ok;
    }

    void setEnvIfUnset(const wchar_t *name, const wchar_t *val)
    {
        if (GetEnvironmentVariableW(name, nullptr, 0) == 0 && GetLastError() == ERROR_ENVVAR_NOT_FOUND)
            SetEnvironmentVariableW(name, val);
    }
}

int WINAPI wWinMain(HINSTANCE hInst, HINSTANCE, PWSTR lpCmdLine, int)
{
    SetProcessDPIAware();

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

    bool forceSetup = false;
    std::wstring iso;
    if (lpCmdLine && lpCmdLine[0] != L'\0')
    {
        iso = lpCmdLine;
        while (!iso.empty() && (iso.front() == L' ' || iso.front() == L'"')) iso.erase(iso.begin());
        while (!iso.empty() && (iso.back() == L' ' || iso.back() == L'"')) iso.pop_back();
        if (iso == L"--setup" || iso == L"/setup")
        {
            forceSetup = true;
            iso.clear();
        }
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
    if (forceSetup || iso.empty() || !hasElf)
    {
        if (!runFirstRunSetupDialog(hInst, dir, iso))
            return 0;
    }

    setEnvIfUnset(L"PS2X_WINDOW_TITLE", L"Boku no Natsuyasumi 2");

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
