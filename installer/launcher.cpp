#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <string>

static void setEnvIfUnset(const wchar_t *name, const wchar_t *val)
{
    if (GetEnvironmentVariableW(name, nullptr, 0) == 0 && GetLastError() == ERROR_ENVVAR_NOT_FOUND)
        SetEnvironmentVariableW(name, val);
}

int WINAPI wWinMain(HINSTANCE, HINSTANCE, PWSTR lpCmdLine, int)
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
    if (iso.empty())
    {
        MessageBoxW(nullptr, L"Game disc image (data\\game.iso) not found.",
                    L"Boku no Natsuyasumi 2", MB_OK | MB_ICONERROR);
        return 1;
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
