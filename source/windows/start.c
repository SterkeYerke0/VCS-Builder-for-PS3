/* starts runtime\pythonw.exe with app\main.py */
#include <windows.h>
#include <stdio.h>
int WINAPI wWinMain(HINSTANCE h, HINSTANCE p, LPWSTR a, int s) {
    static wchar_t d[32768], c[65536];
    GetModuleFileNameW(0, d, 32768); wchar_t *q = wcsrchr(d, L'\\'); if (q) *q = 0;
    _snwprintf(c, 65535, L"%ls\\runtime\\pythonw.exe", d);
    if (GetFileAttributesW(c) == INVALID_FILE_ATTRIBUTES) {
        MessageBoxW(0, L"Please unpack the whole zip first, then start the program from the unpacked folder.", L"VCS Builder for PS3", MB_ICONWARNING); return 1; }
    _snwprintf(c, 65535, L"\"%ls\\runtime\\pythonw.exe\" \"%ls\\app\\main.py\" %ls", d, d, a);
    STARTUPINFOW si = { sizeof si }; PROCESS_INFORMATION pi;
    if (!CreateProcessW(0, c, 0, 0, 0, 0, 0, 0, &si, &pi)) { MessageBoxW(0, L"The program could not be started.", L"VCS Builder for PS3", MB_ICONERROR); return 1; }
    DWORD r = 0; if (*a) { WaitForSingleObject(pi.hProcess, INFINITE); GetExitCodeProcess(pi.hProcess, &r); }
    return r;
}
