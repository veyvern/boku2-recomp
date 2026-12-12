#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>

#include <array>
#include <cstdint>
#include <iostream>
#include <vector>

namespace
{
constexpr wchar_t kWindowClass[] = L"SyntheticGsFrameSmoke";
constexpr UINT_PTR kSmokeTimer = 1;

struct FrameWindow
{
    BITMAPINFO bitmap{};
    std::vector<uint32_t> pixels;
    bool verify{};
};

bool verifyClientPixels(HDC dc, const RECT &client, const FrameWindow &frame)
{
    const int width = frame.bitmap.bmiHeader.biWidth;
    const int height = -frame.bitmap.bmiHeader.biHeight;
    const std::array<POINT, 5> samples{{
        {1, 1}, {width - 2, 1}, {1, height - 2},
        {width - 2, height - 2}, {width / 2, height / 2},
    }};
    for (const auto &point : samples)
    {
        const int windowX = (2 * point.x + 1) * client.right / (2 * width);
        const int windowY = (2 * point.y + 1) * client.bottom / (2 * height);
        const auto pixel = frame.pixels[point.y * width + point.x];
        const COLORREF expected = RGB(pixel >> 16, pixel >> 8, pixel);
        const COLORREF actual = GetPixel(dc, windowX, windowY);
        if (actual != expected)
        {
            std::cerr << "Client pixel at " << windowX << ',' << windowY
                      << ": expected 0x" << std::hex << expected
                      << ", got 0x" << actual << '\n';
            return false;
        }
    }
    return true;
}

LRESULT CALLBACK windowProc(HWND window, UINT message, WPARAM wParam, LPARAM lParam)
{
    switch (message)
    {
    case WM_NCCREATE:
    {
        const auto *creation = reinterpret_cast<const CREATESTRUCTW *>(lParam);
        SetWindowLongPtrW(window, GWLP_USERDATA, reinterpret_cast<LONG_PTR>(creation->lpCreateParams));
        return TRUE;
    }
    case WM_PAINT:
    {
        const auto &frame = *reinterpret_cast<const FrameWindow *>(GetWindowLongPtrW(window, GWLP_USERDATA));
        PAINTSTRUCT paint{};
        HDC dc = BeginPaint(window, &paint);
        RECT client{};
        GetClientRect(window, &client);
        const int width = frame.bitmap.bmiHeader.biWidth;
        const int height = -frame.bitmap.bmiHeader.biHeight;
        SetStretchBltMode(dc, COLORONCOLOR);
        const int lines = StretchDIBits(dc, 0, 0, client.right, client.bottom,
                                         0, 0, width, height, frame.pixels.data(),
                                         &frame.bitmap, DIB_RGB_COLORS, SRCCOPY);
        const bool drawn = lines != 0 && lines != GDI_ERROR;
        const bool passed = drawn && (!frame.verify || verifyClientPixels(dc, client, frame));
        EndPaint(window, &paint);
        if (!passed)
        {
            std::cerr << "Win32 frame presentation failed in WM_PAINT\n";
            PostQuitMessage(1);
        }
        else if (frame.verify)
        {
            const bool visible = IsWindowVisible(window) != FALSE;
            if (visible)
                std::cout << "Win32 window visible: five client pixels matched the synthetic frame\n";
            else
                std::cerr << "Frame painted without a visible window\n";
            PostQuitMessage(visible ? 0 : 1);
        }
        return 0;
    }
    case WM_TIMER:
        std::cerr << "Timed out waiting for a verified Win32 paint\n";
        PostQuitMessage(1);
        return 0;
    case WM_DESTROY:
        PostQuitMessage(0);
        return 0;
    default:
        return DefWindowProcW(window, message, wParam, lParam);
    }
}
}

int showFrameWindow(const unsigned char *rgb, int width, int height, bool verify)
{
    FrameWindow frame{};
    frame.verify = verify;
    frame.bitmap.bmiHeader.biSize = sizeof(BITMAPINFOHEADER);
    frame.bitmap.bmiHeader.biWidth = width;
    frame.bitmap.bmiHeader.biHeight = -height;
    frame.bitmap.bmiHeader.biPlanes = 1;
    frame.bitmap.bmiHeader.biBitCount = 32;
    frame.bitmap.bmiHeader.biCompression = BI_RGB;
    frame.pixels.resize(width * height);
    for (size_t i = 0; i < frame.pixels.size(); ++i)
    {
        frame.pixels[i] = (static_cast<uint32_t>(rgb[3 * i]) << 16) |
                          (static_cast<uint32_t>(rgb[3 * i + 1]) << 8) |
                          rgb[3 * i + 2];
    }

    const HINSTANCE instance = GetModuleHandleW(nullptr);
    WNDCLASSW windowClass{};
    windowClass.lpfnWndProc = windowProc;
    windowClass.hInstance = instance;
    windowClass.hCursor = LoadCursorW(nullptr, MAKEINTRESOURCEW(32512));
    windowClass.lpszClassName = kWindowClass;
    if (!RegisterClassW(&windowClass))
    {
        std::cerr << "RegisterClassW failed: " << GetLastError() << '\n';
        return 1;
    }

    constexpr DWORD style = WS_OVERLAPPED | WS_CAPTION | WS_SYSMENU | WS_MINIMIZEBOX;
    RECT bounds{0, 0, width * 3, height * 3};
    if (!AdjustWindowRect(&bounds, style, FALSE))
    {
        std::cerr << "AdjustWindowRect failed: " << GetLastError() << '\n';
        return 1;
    }
    HWND window = CreateWindowExW(0, kWindowClass, L"Synthetic GS Frame",
                                  style, CW_USEDEFAULT, CW_USEDEFAULT,
                                  bounds.right - bounds.left, bounds.bottom - bounds.top,
                                  nullptr, nullptr, instance, &frame);
    if (!window)
    {
        std::cerr << "CreateWindowExW failed: " << GetLastError() << '\n';
        return 1;
    }
    if (verify && !SetTimer(window, kSmokeTimer, 5000, nullptr))
    {
        std::cerr << "SetTimer failed: " << GetLastError() << '\n';
        DestroyWindow(window);
        return 1;
    }
    ShowWindow(window, SW_SHOWNORMAL);
    UpdateWindow(window);

    MSG message{};
    BOOL result{};
    while ((result = GetMessageW(&message, nullptr, 0, 0)) > 0)
    {
        TranslateMessage(&message);
        DispatchMessageW(&message);
    }
    if (IsWindow(window))
        DestroyWindow(window);
    if (result == -1)
    {
        std::cerr << "GetMessageW failed: " << GetLastError() << '\n';
        return 1;
    }
    return static_cast<int>(message.wParam);
}
