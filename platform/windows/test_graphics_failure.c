/* SPDX-License-Identifier: MPL-2.0
 * Test the Windows error path without opening a native window.
 * Compile this file alone with the same C toolchain as obs_platform.c. */
#define WIN32_LEAN_AND_MEAN
#define _CRT_RAND_S
#include <windows.h>
#include <assert.h>
#include <wchar.h>

static int calls;
static int mock_message(HWND window, LPCWSTR text, LPCWSTR caption, UINT type) {
    assert(window == NULL);
    assert(wcsstr(caption, L"Open BIM Studio"));
    assert(wcsstr(text, L"Vulkan") && wcsstr(text, L"driver"));
    assert((type & MB_ICONERROR) != 0);
    calls++;
    return IDOK;
}

static DWORD processes;
static DWORD mock_console(LPDWORD ids, DWORD size) {
    (void)ids;
    (void)size;
    return processes;
}

#define MessageBoxW mock_message
#define GetConsoleProcessList mock_console
#include "../obs_platform.c"

int main(int argc, char **argv) {
    const char *reason = "Vulkan initialization failed. Check the graphics driver.";
    assert(_putenv_s("CI", "") == 0);
    assert(_putenv_s("OPENAEC_BEHEERD", "") == 0);
    if (argc > 1) {
        assert(strcmp(argv[1], "--api") == 0);
        obs_platform_graphics_failure(reason);
        assert(calls == 0);
        return 0;
    }
    processes = 2;
    obs_platform_graphics_failure(reason);
    assert(calls == 0);
    processes = 1;
    assert(_putenv_s("CI", "true") == 0);
    obs_platform_graphics_failure(reason);
    assert(calls == 0);
    assert(_putenv_s("CI", "") == 0);
    assert(_putenv_s("OPENAEC_BEHEERD", "1") == 0);
    obs_platform_graphics_failure(reason);
    assert(calls == 0);
    assert(_putenv_s("OPENAEC_BEHEERD", "0") == 0);
    obs_platform_graphics_failure(reason);
    assert(calls == 1);
    processes = 0;
    obs_platform_graphics_failure(reason);
    assert(calls == 2);
    return 0;
}
