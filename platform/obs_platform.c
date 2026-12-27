/* SPDX-License-Identifier: MPL-2.0 */
/*
 * The calls of the BIM slice whose C names or types differ between POSIX
 * (glibc) and Windows (the UCRT through llvm-mingw), under one name each,
 * so that the same DynLex source links on both. Built as the static library
 * `libobs_platform.a` before the slice is compiled; the slice calls it as
 * the library "obs_platform". Every number crosses as a 64-bit integer, so
 * no `int`, `long` or `struct timespec` layout reaches DynLex. Paths and
 * text are UTF-8; on Windows paths go through the wide (UTF-16) calls.
 */
#ifndef _WIN32
#define _POSIX_C_SOURCE 200809L
#define _XOPEN_SOURCE 700
#endif

#ifdef _WIN32
#define _CRT_RAND_S
#endif
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <direct.h>
#include <process.h>
#else
#include <fcntl.h>
#ifdef __APPLE__
#include <mach-o/dyld.h>
#endif
#include <limits.h>
#include <pthread.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <unistd.h>
#endif

/* Allocate once per new model. Never derive identity from the file name. */
int64_t obs_platform_project_number(void) {
	uint64_t number = 0;
#ifdef _WIN32
	unsigned int hi, lo;
	if (rand_s(&hi) == 0 && rand_s(&lo) == 0)
		number = ((uint64_t)hi << 32) | lo;
#else
	FILE *random_source = fopen("/dev/urandom", "rb");
	if (random_source) {
		if (fread(&number, sizeof number, 1, random_source) != 1)
			number = 0;
		fclose(random_source);
	}
#endif
	/* Keep the editor usable if the operating system lacks a random source. */
	if (!number) {
		static uint64_t counter;
		struct timespec now = {0};
		timespec_get(&now, TIME_UTC);
		number = ((uint64_t)now.tv_sec << 32) ^ (uint64_t)now.tv_nsec ^ ++counter;
	}
	return (int64_t)(number & INT64_MAX);
}

/* 1 on Windows, 0 elsewhere. */
int64_t obs_platform_is_windows(void) {
#ifdef _WIN32
	return 1;
#else
	return 0;
#endif
}

/* This process's id, for scratch files that must not be shared with other
   running instances. */
int64_t obs_platform_process_id(void) {
#ifdef _WIN32
	return (int64_t)GetCurrentProcessId();
#else
	return (int64_t)getpid();
#endif
}

#ifdef _WIN32
/* `text` (UTF-8) as a new UTF-16 string, or NULL; free it after. */
static wchar_t *obs_platform_wide(const char *text) {
	int count = MultiByteToWideChar(CP_UTF8, 0, text, -1, NULL, 0);
	if (count <= 0)
		return NULL;
	wchar_t *wide = (wchar_t *)malloc((size_t)count * sizeof(wchar_t));
	if (wide == NULL)
		return NULL;
	if (MultiByteToWideChar(CP_UTF8, 0, text, -1, wide, count) != count) {
		free(wide);
		return NULL;
	}
	return wide;
}
#endif

/* A double-clicked Windows process may lose its console on exit. Keep
 * command-line, automated and managed sessions non-interactive. */
int64_t obs_platform_graphics_failure(const char *text) {
    fprintf(stderr, "%s\n", text);
    fflush(stderr);
#ifdef _WIN32
    const char *managed = getenv("OPENAEC_BEHEERD");
    if (getenv("CI") || (managed && strcmp(managed, "1") == 0))
        return 0;
    for (int i = 1; i < __argc; ++i)
        if (strncmp(__argv[i], "--", 2) == 0)
            return 0;
    DWORD ids[2];
    if (GetConsoleProcessList(ids, 2) > 1)
        return 0;
    wchar_t *message = obs_platform_wide(text);
    if (message) {
        MessageBoxW(NULL, message, L"Open BIM Studio", MB_OK | MB_ICONERROR);
        free(message);
        return 1;
    }
#endif
    return 0;
}

/* The folder of the running program, its parts separated by '/', written
 * to `buffer` of `size` bytes with its terminating zero: its length, or -1
 * when it cannot be found or does not fit. */
int64_t obs_platform_executable_folder(char *buffer, int64_t size) {
	if (size <= 1)
		return -1;
#ifdef _WIN32
	static wchar_t widePath[32768];
	DWORD wideLength = GetModuleFileNameW(NULL, widePath, 32768);
	if (wideLength == 0 || wideLength >= 32768)
		return -1;
	int written = WideCharToMultiByte(CP_UTF8, 0, widePath, -1, buffer, (int)size, NULL, NULL);
	if (written <= 0)
		return -1;
	int64_t length = (int64_t)written - 1;
	for (int64_t cursor = 0; cursor < length; cursor++)
		if (buffer[cursor] == '\\')
			buffer[cursor] = '/';
#elif defined(__APPLE__)
    uint32_t capacity = size > UINT32_MAX ? UINT32_MAX : (uint32_t)size;
    if (_NSGetExecutablePath(buffer, &capacity) != 0)
        return -1;
    int64_t length = (int64_t)strlen(buffer);
#else
	ssize_t read = readlink("/proc/self/exe", buffer, (size_t)(size - 1));
	if (read <= 0)
		return -1;
	buffer[read] = 0;
	int64_t length = (int64_t)read;
#endif
	int64_t lastSlash = -1;
	for (int64_t cursor = 0; cursor < length; cursor++)
		if (buffer[cursor] == '/')
			lastSlash = cursor;
	if (lastSlash <= 0)
		return -1;
	buffer[lastSlash] = 0;
	return lastSlash;
}

/* The native IFCX adapter is loaded from the executable directory only.
 * A missing or incompatible library must refuse the save, never fall back
 * to overwriting an opened document with a partial export. */
#ifndef _WIN32
#include <dlfcn.h>
#endif
struct obs_text { const char *bytes; int64_t size; };
typedef int64_t (*obs_prepare_fn)(const struct obs_text *, int64_t);
typedef int64_t (*obs_take_fn)(int64_t, char *, int64_t);

static obs_prepare_fn obs_prepare;
static obs_take_fn obs_take;

static int obs_load_save_library(void) {
    if (obs_prepare && obs_take) return 1;
    char path[32768];
    int64_t length = obs_platform_executable_folder(path, sizeof path);
    if (length <= 0 || length + 40 >= (int64_t)sizeof path) return 0;
#ifdef _WIN32
    strcpy(path + length, "/obs_ifcx_save.dll");
    wchar_t *wide = obs_platform_wide(path);
    if (!wide) return 0;
    HMODULE library = LoadLibraryW(wide);
    free(wide);
    if (!library) return 0;
    obs_prepare = (obs_prepare_fn)GetProcAddress(library, "obs_prepare_v1");
    obs_take = (obs_take_fn)GetProcAddress(library, "obs_take_v1");
#else
#ifdef __APPLE__
    strcpy(path + length, "/libobs_ifcx_save.dylib");
#else
    strcpy(path + length, "/libobs_ifcx_save.so");
#endif
    void *library = dlopen(path, RTLD_NOW | RTLD_LOCAL);
    if (!library) return 0;
    obs_prepare = (obs_prepare_fn)dlsym(library, "obs_prepare_v1");
    obs_take = (obs_take_fn)dlsym(library, "obs_take_v1");
#endif
    return obs_prepare && obs_take;
}

/* Called on the editor thread, followed by reads of the two UTF-8 results. */
int64_t obs_platform_prepare_ifcx(const char *opened, int64_t no, const char *base, int64_t nb,
                                  const char *ours, int64_t nn, const char *current, int64_t nc,
                                  int64_t copy) {
    if (!obs_load_save_library()) return -2;
    const struct obs_text inputs[] = {{opened,no}, {base,nb}, {ours,nn}, {current,nc}};
    return obs_prepare(inputs, copy);
}

int64_t obs_platform_take_ifcx(int64_t index, char *dest, int64_t size) {
    return obs_take ? obs_take(index, dest, size) : -1;
}

/* Sets environment variable `name` to `value` in this process: 0 when it
 * was set. */
int64_t obs_platform_set_environment(const char *name, const char *value) {
#ifdef _WIN32
	return _putenv_s(name, value) == 0 ? 0 : -1;
#else
	return setenv(name, value, 1) == 0 ? 0 : -1;
#endif
}

/* A size of the user interface kept for the running application (pixels;
 * 0 while none is set): slot 0 the browser's width, slot 1 the properties
 * panel's. A negative value reads the slot; another one is stored. */
static int64_t obs_ui_sizes[8];
int64_t obs_platform_ui_size(int64_t slot, int64_t value) {
    if (slot < 0 || slot >= 8) {
        return 0;
    }
    if (value >= 0) {
        obs_ui_sizes[slot] = value;
    }
    return obs_ui_sizes[slot];
}

/* A block of memory kept for the running application by the code that made
 * it (a cache of derived geometry): slot 0 the timber framing's members
 * (architectural/stairs/bim_framing_cache.dl). A null value reads the slot;
 * another one is stored. */
static void *obs_memo_slots[8];
void *obs_platform_memo(int64_t slot, void *value) {
    if (slot < 0 || slot >= 8) {
        return 0;
    }
    if (value != 0) {
        obs_memo_slots[slot] = value;
    }
    return obs_memo_slots[slot];
}

/* Seconds since 1970-01-01 UTC. */
int64_t obs_platform_wall_seconds(void) {
#ifdef _WIN32
	return (int64_t)_time64(NULL);
#else
	return (int64_t)time(NULL);
#endif
}

/* A monotonic clock in microseconds, for measuring; -1 when it fails. */
int64_t obs_platform_monotonic_microseconds(void) {
#ifdef _WIN32
	LARGE_INTEGER frequency;
	LARGE_INTEGER count;
	if (!QueryPerformanceFrequency(&frequency) || !QueryPerformanceCounter(&count) || frequency.QuadPart <= 0)
		return -1;
	int64_t whole = count.QuadPart / frequency.QuadPart;
	int64_t rest = count.QuadPart % frequency.QuadPart;
	return whole * 1000000 + (rest * 1000000) / frequency.QuadPart;
#else
	struct timespec reading;
	if (clock_gettime(CLOCK_MONOTONIC, &reading) != 0)
		return -1;
	return (int64_t)reading.tv_sec * 1000000 + (int64_t)reading.tv_nsec / 1000;
#endif
}

/* The calendar of `seconds` (since 1970, UTC), in local time when `local`
 * is not 0, else in UTC, written to `fields`: year, month (1 to 12), day,
 * hour, minute, second. 0 when it was; thread-safe on both platforms. */
int64_t obs_platform_calendar(int64_t seconds, int64_t local, int64_t *fields) {
	struct tm calendar;
	memset(&calendar, 0, sizeof calendar);
#ifdef _WIN32
	__time64_t moment = (__time64_t)seconds;
	errno_t failed = local ? _localtime64_s(&calendar, &moment) : _gmtime64_s(&calendar, &moment);
	if (failed != 0)
		return -1;
#else
	time_t moment = (time_t)seconds;
	struct tm *made = local ? localtime_r(&moment, &calendar) : gmtime_r(&moment, &calendar);
	if (made == NULL)
		return -1;
#endif
	fields[0] = (int64_t)calendar.tm_year + 1900;
	fields[1] = (int64_t)calendar.tm_mon + 1;
	fields[2] = calendar.tm_mday;
	fields[3] = calendar.tm_hour;
	fields[4] = calendar.tm_min;
	fields[5] = calendar.tm_sec;
	return 0;
}

/* Makes directory `path` (its parent must exist): 0 when it was made or
 * already was there. */
int64_t obs_platform_make_directory(const char *path) {
#ifdef _WIN32
	wchar_t *wide = obs_platform_wide(path);
	if (wide == NULL)
		return -1;
	int made = _wmkdir(wide);
	DWORD attributes = GetFileAttributesW(wide);
	free(wide);
	if (made == 0)
		return 0;
	return (attributes != INVALID_FILE_ATTRIBUTES && (attributes & FILE_ATTRIBUTE_DIRECTORY)) ? 0 : -1;
#else
	if (mkdir(path, 0755) == 0)
		return 0;
	struct stat status;
	return (stat(path, &status) == 0 && S_ISDIR(status.st_mode)) ? 0 : -1;
#endif
}

/* `path` made absolute (resolved where it exists), written to `buffer` of
 * `size` bytes with its terminating zero: its length, or -1 when it does
 * not fit or cannot be made. */
int64_t obs_platform_absolute_path(const char *path, char *buffer, int64_t size) {
	if (size <= 0)
		return -1;
#ifdef _WIN32
	wchar_t *wide = obs_platform_wide(path);
	if (wide == NULL)
		return -1;
	wchar_t *full = _wfullpath(NULL, wide, 0);
	free(wide);
	if (full == NULL)
		return -1;
	int written = WideCharToMultiByte(CP_UTF8, 0, full, -1, buffer, (int)size, NULL, NULL);
	free(full);
	if (written <= 0)
		return -1;
	return (int64_t)written - 1;
#else
	char *resolved = realpath(path, NULL);
	if (resolved != NULL) {
		size_t length = strlen(resolved);
		if ((int64_t)length + 1 > size) {
			free(resolved);
			return -1;
		}
		memcpy(buffer, resolved, length + 1);
		free(resolved);
		return (int64_t)length;
	}
	/* Not there (yet): from the working directory, as it is written. */
	size_t pathLength = strlen(path);
	if (path[0] == '/') {
		if ((int64_t)pathLength + 1 > size)
			return -1;
		memcpy(buffer, path, pathLength + 1);
		return (int64_t)pathLength;
	}
	if (getcwd(buffer, (size_t)size) == NULL)
		return -1;
	size_t folderLength = strlen(buffer);
	if ((int64_t)(folderLength + 1 + pathLength + 1) > size)
		return -1;
	buffer[folderLength] = '/';
	memcpy(buffer + folderLength + 1, path, pathLength + 1);
	return (int64_t)(folderLength + 1 + pathLength);
#endif
}

/* Check the directory entry as well as file identity. An open document
 * removed or replaced by another writer is still the same save target. */
#ifdef _WIN32
typedef BY_HANDLE_FILE_INFORMATION obs_file_id;

static int obs_same_id(const obs_file_id *a, const obs_file_id *b) {
	return a->dwVolumeSerialNumber == b->dwVolumeSerialNumber &&
		a->nFileIndexHigh == b->nFileIndexHigh && a->nFileIndexLow == b->nFileIndexLow;
}

static int obs_lookup_id(const char *path, obs_file_id *info) {
	wchar_t *wide = obs_platform_wide(path);
	if (!wide)
		return -1;
	HANDLE file = CreateFileW(wide, 0, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
		NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
	DWORD error = GetLastError();
	free(wide);
	if (file == INVALID_HANDLE_VALUE)
		return error == ERROR_FILE_NOT_FOUND || error == ERROR_PATH_NOT_FOUND ? 0 : -1;
	BOOL valid = GetFileInformationByHandle(file, info);
	CloseHandle(file);
	return valid ? 1 : -1;
}

static wchar_t *obs_full_name(const char *path) {
	wchar_t *wide = obs_platform_wide(path);
	wchar_t *full = wide ? _wfullpath(NULL, wide, 0) : NULL;
	free(wide);
	return full;
}

static int obs_same_entry(const char *source, const char *destination) {
	wchar_t *a = obs_full_name(source), *b = obs_full_name(destination);
	int same = a && b ? CompareStringOrdinal(a, -1, b, -1, TRUE) : 0;
	free(a);
	free(b);
	return same ? same == CSTR_EQUAL : -1;
}
#else
typedef struct stat obs_file_id;

static int obs_same_id(const obs_file_id *a, const obs_file_id *b) {
	return a->st_dev == b->st_dev && a->st_ino == b->st_ino;
}

static int obs_lookup_id(const char *path, obs_file_id *info) {
	if (stat(path, info) == 0)
		return 1;
	return errno == ENOENT ? 0 : -1;
}

static int obs_parent_id(const char *path, const char *slash, obs_file_id *info) {
	if (!slash || path == slash)
		return obs_lookup_id(slash ? "/" : ".", info);
	char *parent = strndup(path, (size_t)(slash - path));
	int result = parent ? obs_lookup_id(parent, info) : -1;
	free(parent);
	return result;
}

static int obs_same_entry(const char *source, const char *destination) {
	const char *a = strrchr(source, '/'), *b = strrchr(destination, '/');
	if (strcmp(a ? a + 1 : source, b ? b + 1 : destination) != 0)
		return 0;
	obs_file_id left, right;
	if (obs_parent_id(source, a, &left) != 1 || obs_parent_id(destination, b, &right) != 1)
		return -1;
	return obs_same_id(&left, &right);
}
#endif

/* 1 requires rereading and merging, 0 is Save As, -1 refuses an
 * ambiguous destination. Never classify a moving target as a copy. */
int64_t obs_platform_same_file(const char *source, const char *destination) {
	obs_file_id target, original, checked;
	int entry = obs_same_entry(source, destination);
	int exists = obs_lookup_id(destination, &target);
	int opened = obs_lookup_id(source, &original);
	if (entry < 0 || exists < 0 || opened < 0)
		return -1;
	if (exists && opened && obs_same_id(&target, &original))
		return 1;
	if (entry)
		return !exists && !opened ? 1 : -1;
	if (obs_lookup_id(destination, &checked) != exists || (exists && !obs_same_id(&target, &checked)))
		return -1;
	return 0;
}

/* The size of open file `handle` in bytes (64-bit on both platforms), its
 * position put back at the start; -1 when it cannot be read. */
int64_t obs_platform_file_size(FILE *handle) {
#ifdef _WIN32
	if (_fseeki64(handle, 0, SEEK_END) != 0)
		return -1;
	int64_t size = (int64_t)_ftelli64(handle);
	if (_fseeki64(handle, 0, SEEK_SET) != 0)
		return -1;
#else
	if (fseeko(handle, 0, SEEK_END) != 0)
		return -1;
	int64_t size = (int64_t)ftello(handle);
	if (fseeko(handle, 0, SEEK_SET) != 0)
		return -1;
#endif
	return size;
}

/* Saving a file safely: the content goes to a scratch file in the target's
 * folder, which is flushed to the disk (`obs_platform_sync_file`) and only
 * then put in the target's place in one step (`obs_platform_replace_file`).
 * A save that fails or is cut short leaves the old file as it was. */

/* Flushes the closed file at `path` to the disk (fsync, FlushFileBuffers on
 * Windows): 0 when its content is on the disk, -1 when it cannot be. */
int64_t obs_platform_sync_file(const char *path) {
#ifdef _WIN32
	wchar_t *wide = obs_platform_wide(path);
	if (wide == NULL)
		return -1;
	HANDLE file = CreateFileW(wide, GENERIC_WRITE, FILE_SHARE_READ | FILE_SHARE_WRITE, NULL,
		OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
	free(wide);
	if (file == INVALID_HANDLE_VALUE)
		return -1;
	BOOL flushed = FlushFileBuffers(file);
	CloseHandle(file);
	return flushed ? 0 : -1;
#else
	int descriptor = open(path, O_RDONLY);
	if (descriptor < 0)
		return -1;
	int synced = fsync(descriptor);
	int closed = close(descriptor);
	return (synced == 0 && closed == 0) ? 0 : -1;
#endif
}

/* Puts the file `from` in the place of the file `to` in one step, replacing
 * it when it is there (rename; MoveFileExW with MOVEFILE_REPLACE_EXISTING
 * and MOVEFILE_WRITE_THROUGH on Windows): a reader sees the old file or the
 * new one, never a part. Both lie in the same folder. On POSIX a `to` that
 * is a symbolic link has its target replaced (the link stays), the new file
 * takes the old one's permissions, and the folder is flushed after, so that
 * the rename itself survives a power loss. 0 when it was replaced. */
int64_t obs_platform_replace_file(const char *from, const char *to) {
#ifdef _WIN32
	wchar_t *wideFrom = obs_platform_wide(from);
	wchar_t *wideTo = obs_platform_wide(to);
	BOOL moved = FALSE;
	if (wideFrom != NULL && wideTo != NULL)
		moved = MoveFileExW(wideFrom, wideTo, MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH);
	free(wideFrom);
	free(wideTo);
	return moved ? 0 : -1;
#else
	char *resolved = NULL;
	struct stat linkStatus;
	if (lstat(to, &linkStatus) == 0 && S_ISLNK(linkStatus.st_mode))
		resolved = realpath(to, NULL);
	const char *target = resolved != NULL ? resolved : to;
	struct stat targetStatus;
	if (stat(target, &targetStatus) == 0 && S_ISREG(targetStatus.st_mode))
		chmod(from, targetStatus.st_mode & 07777);
	int renamed = rename(from, target);
	if (renamed == 0) {
		/* The folder that holds the new name. */
		const char *slash = strrchr(target, '/');
		char *folder = NULL;
		if (slash == NULL)
			folder = strdup(".");
		else if (slash == target)
			folder = strdup("/");
		else
			folder = strndup(target, (size_t)(slash - target));
		if (folder != NULL) {
			int descriptor = open(folder, O_RDONLY);
			if (descriptor >= 0) {
				fsync(descriptor);
				close(descriptor);
			}
			free(folder);
		}
	}
	free(resolved);
	return renamed == 0 ? 0 : -1;
#endif
}

/* Removes the file at `path` (never a folder): 0 when it was removed. */
int64_t obs_platform_remove_file(const char *path) {
#ifdef _WIN32
	wchar_t *wide = obs_platform_wide(path);
	if (wide == NULL)
		return -1;
	BOOL removed = DeleteFileW(wide);
	free(wide);
	return removed ? 0 : -1;
#else
	return unlink(path) == 0 ? 0 : -1;
#endif
}

/* A thread of its own running `entry` with `argument`, its stack
 * `stackBytes` large: its handle is written to `handle`; 0 when it started. */
typedef void *(*obs_platform_entry)(void *);

#ifdef _WIN32
struct obs_platform_start {
	obs_platform_entry entry;
	void *argument;
};

static unsigned __stdcall obs_platform_trampoline(void *startValue) {
	struct obs_platform_start start = *(struct obs_platform_start *)startValue;
	free(startValue);
	start.entry(start.argument);
	return 0;
}
#endif

int64_t obs_platform_start_thread(obs_platform_entry entry, void *argument, int64_t stackBytes, int64_t *handle) {
#ifdef _WIN32
	struct obs_platform_start *start = (struct obs_platform_start *)malloc(sizeof *start);
	if (start == NULL)
		return -1;
	start->entry = entry;
	start->argument = argument;
	uintptr_t made = _beginthreadex(NULL, (unsigned)stackBytes, obs_platform_trampoline, start, 0, NULL);
	if (made == 0) {
		free(start);
		return -1;
	}
	*handle = (int64_t)made;
	return 0;
#else
	pthread_attr_t attributes;
	if (pthread_attr_init(&attributes) != 0)
		return -1;
	pthread_attr_setstacksize(&attributes, (size_t)stackBytes);
	pthread_t thread;
	int failed = pthread_create(&thread, &attributes, entry, argument);
	pthread_attr_destroy(&attributes);
	if (failed != 0)
		return -1;
	*handle = (int64_t)thread;
	return 0;
#endif
}

/* Waits for the thread `handle` names to end and lets it go: 0 when it did. */
int64_t obs_platform_join_thread(int64_t handle) {
#ifdef _WIN32
	HANDLE thread = (HANDLE)(uintptr_t)handle;
	DWORD waited = WaitForSingleObject(thread, INFINITE);
	CloseHandle(thread);
	return waited == WAIT_OBJECT_0 ? 0 : -1;
#else
	return pthread_join((pthread_t)handle, NULL) == 0 ? 0 : -1;
#endif
}

/* The names of the folders (`wantFolders` 1) or of the plain files (0)
 * inside folder `path`, sorted, one a line, written to `buffer` of `size`
 * bytes with a terminating zero: the text's length, or -1 when the folder
 * cannot be read or the names do not fit. Names starting with a dot are left
 * out. */
#ifndef _WIN32
#include <dirent.h>
#include <fcntl.h>
#include <signal.h>
#include <sys/wait.h>
#endif

static int obs_platform_compare_names(const void *left, const void *right) {
	return strcmp(*(const char *const *)left, *(const char *const *)right);
}

static int64_t obs_platform_list_entries(const char *path, int wantFolders, char *buffer, int64_t size) {
	if (size <= 0)
		return -1;
	char **names = NULL;
	size_t count = 0, room = 0;
	int failed = 0;
#ifdef _WIN32
	size_t pathLength = strlen(path);
	char *pattern = (char *)malloc(pathLength + 3);
	if (pattern == NULL)
		return -1;
	memcpy(pattern, path, pathLength);
	memcpy(pattern + pathLength, "\\*", 3);
	wchar_t *wide = obs_platform_wide(pattern);
	free(pattern);
	if (wide == NULL)
		return -1;
	WIN32_FIND_DATAW found;
	HANDLE search = FindFirstFileW(wide, &found);
	free(wide);
	if (search == INVALID_HANDLE_VALUE)
		return -1;
	do {
		int isFolder = (found.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) != 0;
		if (isFolder != wantFolders || found.cFileName[0] == L'.')
			continue;
		int needed = WideCharToMultiByte(CP_UTF8, 0, found.cFileName, -1, NULL, 0, NULL, NULL);
		char *name = needed > 0 ? (char *)malloc((size_t)needed) : NULL;
		if (name == NULL) {
			failed = 1;
			break;
		}
		WideCharToMultiByte(CP_UTF8, 0, found.cFileName, -1, name, needed, NULL, NULL);
		if (count == room) {
			room = room ? room * 2 : 16;
			char **grown = (char **)realloc(names, room * sizeof *names);
			if (grown == NULL) {
				free(name);
				failed = 1;
				break;
			}
			names = grown;
		}
		names[count++] = name;
	} while (FindNextFileW(search, &found));
	FindClose(search);
#else
	DIR *folder = opendir(path);
	if (folder == NULL)
		return -1;
	struct dirent *entry;
	while ((entry = readdir(folder)) != NULL) {
		if (entry->d_name[0] == '.')
			continue;
		size_t pathLength = strlen(path), nameLength = strlen(entry->d_name);
		char *whole = (char *)malloc(pathLength + nameLength + 2);
		if (whole == NULL) {
			failed = 1;
			break;
		}
		memcpy(whole, path, pathLength);
		whole[pathLength] = '/';
		memcpy(whole + pathLength + 1, entry->d_name, nameLength + 1);
		struct stat status;
		int known = stat(whole, &status) == 0;
		int wanted = known && (wantFolders ? S_ISDIR(status.st_mode) : S_ISREG(status.st_mode));
		free(whole);
		if (!wanted)
			continue;
		char *name = (char *)malloc(nameLength + 1);
		if (name == NULL) {
			failed = 1;
			break;
		}
		memcpy(name, entry->d_name, nameLength + 1);
		if (count == room) {
			room = room ? room * 2 : 16;
			char **grown = (char **)realloc(names, room * sizeof *names);
			if (grown == NULL) {
				free(name);
				failed = 1;
				break;
			}
			names = grown;
		}
		names[count++] = name;
	}
	closedir(folder);
#endif
	int64_t written = 0;
	if (!failed) {
		if (count > 1)
			qsort(names, count, sizeof *names, obs_platform_compare_names);
		for (size_t index = 0; index < count; index++) {
			size_t nameLength = strlen(names[index]);
			if (written + (int64_t)nameLength + 2 > size) {
				failed = 1;
				break;
			}
			memcpy(buffer + written, names[index], nameLength);
			written += (int64_t)nameLength;
			buffer[written++] = '\n';
		}
	}
	for (size_t index = 0; index < count; index++)
		free(names[index]);
	free(names);
	if (failed)
		return -1;
	buffer[written] = 0;
	return written;
}

int64_t obs_platform_list_folders(const char *path, char *buffer, int64_t size) {
	return obs_platform_list_entries(path, 1, buffer, size);
}

int64_t obs_platform_list_files(const char *path, char *buffer, int64_t size) {
	return obs_platform_list_entries(path, 0, buffer, size);
}

/* Whether a process with id `processId` runs now (1) or not (0), for
 * scratch files named after the process that wrote them: one whose process
 * is gone is left over. A process of another user counts as running. */
int64_t obs_platform_process_running(int64_t processId) {
	if (processId <= 0)
		return 0;
#ifdef _WIN32
	HANDLE process = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, (DWORD)processId);
	if (process == NULL)
		return GetLastError() == ERROR_ACCESS_DENIED ? 1 : 0;
	DWORD code = 0;
	BOOL read = GetExitCodeProcess(process, &code);
	CloseHandle(process);
	return (!read || code == STILL_ACTIVE) ? 1 : 0;
#else
	if (kill((pid_t)processId, 0) == 0)
		return 1;
	return errno == EPERM ? 1 : 0;
#endif
}

/* Starts a program of its own: `arguments` are its command line, one
 * argument a line, the first the program (found on the PATH when it holds
 * no slash); `environment` are NAME=VALUE lines added to this process's
 * environment for it; it runs in folder `directory`, reads nothing, and
 * its output and errors go to the file `logPath` (written anew). Returns a
 * handle for `obs_platform_process_status` and `obs_platform_stop_process`,
 * or -1 when it could not be started. The handle must be given to one of
 * those until it reports the end, which lets the process go. */
#ifdef _WIN32
/* One argument appended to a Windows command line, quoted as
 * CommandLineToArgvW reads it back. */
static void obs_platform_append_argument(wchar_t *line, size_t *used, const wchar_t *argument) {
	if (*used > 0)
		line[(*used)++] = L' ';
	line[(*used)++] = L'"';
	size_t slashes = 0;
	for (const wchar_t *cursor = argument; *cursor; cursor++) {
		if (*cursor == L'\\') {
			slashes++;
		} else if (*cursor == L'"') {
			for (size_t repeat = 0; repeat < slashes + 1; repeat++)
				line[(*used)++] = L'\\';
			slashes = 0;
		} else {
			slashes = 0;
		}
		line[(*used)++] = *cursor;
	}
	for (size_t repeat = 0; repeat < slashes; repeat++)
		line[(*used)++] = L'\\';
	line[(*used)++] = L'"';
	line[*used] = 0;
}
#endif

int64_t obs_platform_start_process(const char *arguments, const char *environment, const char *directory, const char *logPath) {
	if (arguments == NULL || arguments[0] == 0 || arguments[0] == '\n')
		return -1;
#ifdef _WIN32
	/* Each argument at most doubles and gains two quotes and a space. */
	size_t length = strlen(arguments);
	wchar_t *line = (wchar_t *)calloc(length * 2 + 16 + 3 * (length + 1), sizeof *line);
	char *copy = (char *)malloc(length + 1);
	if (line == NULL || copy == NULL) {
		free(line);
		free(copy);
		return -1;
	}
	memcpy(copy, arguments, length + 1);
	size_t used = 0;
	for (char *start = copy; *start;) {
		char *end = strchr(start, '\n');
		if (end != NULL)
			*end = 0;
		if (*start) {
			wchar_t *wideArgument = obs_platform_wide(start);
			if (wideArgument != NULL) {
				obs_platform_append_argument(line, &used, wideArgument);
				free(wideArgument);
			}
		}
		if (end == NULL)
			break;
		start = end + 1;
	}
	free(copy);
	/* The child's environment: this process's, with the additions set
	 * for the moment of the start and taken away again. */
	size_t environmentLength = environment ? strlen(environment) : 0;
	char *additions = (char *)malloc(environmentLength + 1);
	if (additions == NULL) {
		free(line);
		return -1;
	}
	memcpy(additions, environment ? environment : "", environmentLength + 1);
	for (char *start = additions; *start;) {
		char *end = strchr(start, '\n');
		if (end != NULL)
			*end = 0;
		char *equals = strchr(start, '=');
		if (equals != NULL) {
			*equals = 0;
			_putenv_s(start, equals + 1);
			*equals = '=';
		}
		if (end == NULL)
			break;
		*end = '\n';
		start = end + 1;
	}
	SECURITY_ATTRIBUTES inherit = {sizeof inherit, NULL, TRUE};
	wchar_t *wideLog = obs_platform_wide(logPath);
	wchar_t *wideDirectory = obs_platform_wide(directory);
	HANDLE log = wideLog ? CreateFileW(wideLog, GENERIC_WRITE, FILE_SHARE_READ, &inherit, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL) : INVALID_HANDLE_VALUE;
	HANDLE nothing = CreateFileW(L"NUL", GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, &inherit, OPEN_EXISTING, 0, NULL);
	STARTUPINFOW start;
	memset(&start, 0, sizeof start);
	start.cb = sizeof start;
	start.dwFlags = STARTF_USESTDHANDLES;
	start.hStdInput = nothing;
	start.hStdOutput = log;
	start.hStdError = log;
	PROCESS_INFORMATION made;
	memset(&made, 0, sizeof made);
	BOOL started = log != INVALID_HANDLE_VALUE && wideDirectory != NULL &&
		CreateProcessW(NULL, line, NULL, NULL, TRUE, CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP, NULL, wideDirectory, &start, &made);
	for (char *startName = additions; *startName;) {
		char *end = strchr(startName, '\n');
		if (end != NULL)
			*end = 0;
		char *equals = strchr(startName, '=');
		if (equals != NULL) {
			*equals = 0;
			_putenv_s(startName, "");
		}
		if (end == NULL)
			break;
		startName = end + 1;
	}
	free(additions);
	free(line);
	free(wideLog);
	free(wideDirectory);
	if (log != INVALID_HANDLE_VALUE)
		CloseHandle(log);
	if (nothing != INVALID_HANDLE_VALUE)
		CloseHandle(nothing);
	if (!started)
		return -1;
	CloseHandle(made.hThread);
	return (int64_t)(uintptr_t)made.hProcess;
#else
	/* Everything the child needs is prepared before the fork: after it
	 * only calls that are safe between fork and exec are made. */
	size_t length = strlen(arguments);
	char *copy = (char *)malloc(length + 1);
	if (copy == NULL)
		return -1;
	memcpy(copy, arguments, length + 1);
	size_t count = 1;
	for (size_t index = 0; index < length; index++)
		if (copy[index] == '\n')
			count++;
	char **vector = (char **)calloc(count + 1, sizeof *vector);
	if (vector == NULL) {
		free(copy);
		return -1;
	}
	size_t filled = 0;
	for (char *start = copy; *start;) {
		char *end = strchr(start, '\n');
		if (end != NULL)
			*end = 0;
		if (*start)
			vector[filled++] = start;
		if (end == NULL)
			break;
		start = end + 1;
	}
	size_t environmentLength = environment ? strlen(environment) : 0;
	char *additions = (char *)malloc(environmentLength + 1);
	if (additions == NULL || filled == 0) {
		free(additions);
		free(vector);
		free(copy);
		return -1;
	}
	memcpy(additions, environment ? environment : "", environmentLength + 1);
	pid_t child = fork();
	if (child == 0) {
		/* Its own process group, so that stopping it reaches what it
		 * started too. */
		setpgid(0, 0);
		if (chdir(directory) != 0)
			_exit(126);
		int log = open(logPath, O_WRONLY | O_CREAT | O_TRUNC, 0644);
		int nothing = open("/dev/null", O_RDONLY);
		if (log < 0 || nothing < 0)
			_exit(126);
		dup2(nothing, 0);
		dup2(log, 1);
		dup2(log, 2);
		for (int descriptor = 3; descriptor < 1024; descriptor++)
			close(descriptor);
		for (char *start = additions; *start;) {
			char *end = strchr(start, '\n');
			if (end != NULL)
				*end = 0;
			char *equals = strchr(start, '=');
			if (equals != NULL) {
				*equals = 0;
				setenv(start, equals + 1, 1);
			}
			if (end == NULL)
				break;
			start = end + 1;
		}
		execvp(vector[0], vector);
		_exit(127);
	}
	free(additions);
	free(vector);
	free(copy);
	if (child < 0)
		return -1;
	setpgid(child, child);
	return (int64_t)child;
#endif
}

/* Whether the process `handle` names still runs: -1 while it does, else
 * how it ended (its exit code, 0 to 255; 128 plus the signal that ended it;
 * 127 when the program could not be run, 126 when its folder or log could
 * not be opened) and the handle is let go. */
static int64_t obs_platform_read_status(int64_t handle, int blocking) {
#ifdef _WIN32
	HANDLE process = (HANDLE)(uintptr_t)handle;
	if (WaitForSingleObject(process, blocking ? INFINITE : 0) == WAIT_TIMEOUT)
		return -1;
	DWORD code = 255;
	GetExitCodeProcess(process, &code);
	CloseHandle(process);
	return (int64_t)(code & 0xffffu);
#else
	int status = 0;
	pid_t ended;
	do {
		ended = waitpid((pid_t)handle, &status, blocking ? 0 : WNOHANG);
	} while (ended < 0 && errno == EINTR);
	if (ended == 0)
		return -1;
	if (ended < 0)
		return 255;
	if (WIFEXITED(status))
		return WEXITSTATUS(status);
	if (WIFSIGNALED(status))
		return 128 + WTERMSIG(status);
	return 255;
#endif
}

int64_t obs_platform_process_status(int64_t handle) {
	return obs_platform_read_status(handle, 0);
}

/* The drawing import needs the complete conversion before it creates an
 * undo step. Use the same argument handling as the extension processes. */
int64_t obs_platform_run_converter(const char *arguments, const char *logPath) {
	int64_t handle = obs_platform_start_process(arguments, "", ".", logPath);
	return handle < 0 ? -1 : obs_platform_read_status(handle, 1);
}

/* Stops the process `handle` names at once (with what it started, where
 * the platform tells) and lets the handle go: 0 when it is gone. */
int64_t obs_platform_stop_process(int64_t handle) {
#ifdef _WIN32
	HANDLE process = (HANDLE)(uintptr_t)handle;
	TerminateProcess(process, 137);
	DWORD waited = WaitForSingleObject(process, 5000);
	CloseHandle(process);
	return waited == WAIT_OBJECT_0 ? 0 : -1;
#else
	pid_t child = (pid_t)handle;
	if (child <= 1)
		return -1;
	if (kill(-child, SIGKILL) != 0)
		kill(child, SIGKILL);
	int status = 0;
	return waitpid(child, &status, 0) == child ? 0 : -1;
#endif
}

/* HarfBuzz is the native OpenType shaping service. Keep its types behind
 * this bridge: DynLex sees only six signed 64-bit fields per shaped glyph.
 * Atlas faces have a fixed pixel size and remain alive for the atlas lifetime.
 * https://harfbuzz.github.io/harfbuzz-hb-ft.html
 */
#ifndef _WIN32
#include <dlfcn.h>
#endif

struct obs_shaped_glyph {
    int64_t glyph, cluster, advance_x, advance_y, offset_x, offset_y;
};
_Static_assert(sizeof(struct obs_shaped_glyph) == 48, "DynLex shaped glyph ABI");
struct obs_hb_info { uint32_t glyph, mask, cluster, private1, private2; };
struct obs_hb_position { int32_t ax, ay, ox, oy; uint32_t private1; };
struct obs_hb_api {
    void *(*font_create)(void *);
    void (*font_destroy)(void *);
    void *(*buffer_create)(void);
    void (*buffer_destroy)(void *);
    void (*buffer_add)(void *, const char *, int, unsigned, int);
    void (*buffer_guess)(void *);
    void (*shape)(void *, void *, const void *, unsigned);
    struct obs_hb_info *(*infos)(void *, unsigned *);
    struct obs_hb_position *(*positions)(void *, unsigned *);
};
static struct obs_hb_api obs_hb;
static int obs_hb_state;
#ifdef _WIN32
static SRWLOCK obs_shape_lock = SRWLOCK_INIT;
#define OBS_SHAPE_LOCK() AcquireSRWLockExclusive(&obs_shape_lock)
#define OBS_SHAPE_UNLOCK() ReleaseSRWLockExclusive(&obs_shape_lock)
#else
static pthread_mutex_t obs_shape_lock = PTHREAD_MUTEX_INITIALIZER;
#define OBS_SHAPE_LOCK() pthread_mutex_lock(&obs_shape_lock)
#define OBS_SHAPE_UNLOCK() pthread_mutex_unlock(&obs_shape_lock)
#endif

static int obs_hb_load(void) {
    if (obs_hb_state) return obs_hb_state > 0;
#ifdef _WIN32
    HMODULE module = LoadLibraryW(L"harfbuzz.dll");
    if (!module) module = LoadLibraryW(L"harfbuzz-0.dll");
    if (!module) module = LoadLibraryW(L"libharfbuzz-0.dll");
#define OBS_HB_SYMBOL(field, name) do { \
    FARPROC symbol = GetProcAddress(module, name); \
    if (!symbol || sizeof(symbol) != sizeof(obs_hb.field)) return 0; \
    memcpy(&obs_hb.field, &symbol, sizeof(symbol)); \
} while (0)
#else
#ifdef __APPLE__
    void *module = dlopen("@executable_path/../lib/libharfbuzz.0.dylib", RTLD_NOW | RTLD_LOCAL);
    if (!module) module = dlopen("libharfbuzz.0.dylib", RTLD_NOW | RTLD_LOCAL);
#else
    void *module = dlopen("libharfbuzz.so.0", RTLD_NOW | RTLD_LOCAL);
#endif
#define OBS_HB_SYMBOL(field, name) do { \
    void *symbol = dlsym(module, name); \
    if (!symbol || sizeof(symbol) != sizeof(obs_hb.field)) return 0; \
    memcpy(&obs_hb.field, &symbol, sizeof(symbol)); \
} while (0)
#endif
    obs_hb_state = -1;
    if (!module) return 0;
    OBS_HB_SYMBOL(font_create, "hb_ft_font_create_referenced");
    OBS_HB_SYMBOL(font_destroy, "hb_font_destroy");
    OBS_HB_SYMBOL(buffer_create, "hb_buffer_create");
    OBS_HB_SYMBOL(buffer_destroy, "hb_buffer_destroy");
    OBS_HB_SYMBOL(buffer_add, "hb_buffer_add_utf8");
    OBS_HB_SYMBOL(buffer_guess, "hb_buffer_guess_segment_properties");
    OBS_HB_SYMBOL(shape, "hb_shape");
    OBS_HB_SYMBOL(infos, "hb_buffer_get_glyph_infos");
    OBS_HB_SYMBOL(positions, "hb_buffer_get_glyph_positions");
#undef OBS_HB_SYMBOL
    obs_hb_state = 1;
    return 1;
}

int64_t obs_platform_has_text_shaper(void) {
    OBS_SHAPE_LOCK();
    int available = obs_hb_load();
    OBS_SHAPE_UNLOCK();
    return available;
}

/* A bounded cache avoids reshaping static UI labels on every frame. Hashes
 * select a bucket; face, byte count and bytes must also match exactly. */
#define OBS_SHAPE_SLOTS 2048
#define OBS_SHAPE_BUDGET (8u * 1024u * 1024u)
struct obs_shape_cache_entry {
    void *face;
    uint64_t hash;
    size_t bytes, count;
    char *text;
    struct obs_shaped_glyph *glyphs;
};
static struct obs_shape_cache_entry obs_shape_cache[OBS_SHAPE_SLOTS];
static size_t obs_shape_bytes;

static void obs_shape_drop(struct obs_shape_cache_entry *entry) {
    if (entry->text) obs_shape_bytes -= entry->bytes + 1 + entry->count * sizeof(*entry->glyphs);
    free(entry->text);
    free(entry->glyphs);
    memset(entry, 0, sizeof(*entry));
}

/* NULL output queries the required glyph count; insufficient capacity
 * returns its negative. All glyph positions are FreeType 26.6 pixel units. */
int64_t obs_platform_shape_utf8(void *face, const char *text, int64_t bytes,
                              struct obs_shaped_glyph *output, int64_t capacity) {
    if (!face || !text || bytes < 0 || bytes > 4096 || capacity < 0) return -1;
    if (bytes == 0) return 0;
    uint64_t hash = UINT64_C(14695981039346656037);
    for (int64_t i = 0; i < bytes; ++i) hash = (hash ^ (unsigned char)text[i]) * UINT64_C(1099511628211);
    OBS_SHAPE_LOCK();
    if (!obs_hb_load()) { OBS_SHAPE_UNLOCK(); return -1; }
    struct obs_shape_cache_entry *entry = &obs_shape_cache[hash % OBS_SHAPE_SLOTS];
    if (!(entry->face == face && entry->hash == hash && entry->bytes == (size_t)bytes &&
          entry->text && memcmp(entry->text, text, (size_t)bytes) == 0)) {
        void *font = obs_hb.font_create(face);
        void *buffer = obs_hb.buffer_create();
        if (!font || !buffer) {
            if (font) obs_hb.font_destroy(font);
            if (buffer) obs_hb.buffer_destroy(buffer);
            OBS_SHAPE_UNLOCK(); return -1;
        }
        obs_hb.buffer_add(buffer, text, (int)bytes, 0, (int)bytes);
        obs_hb.buffer_guess(buffer);
        obs_hb.shape(font, buffer, NULL, 0);
        unsigned count = 0, position_count = 0;
        struct obs_hb_info *infos = obs_hb.infos(buffer, &count);
        struct obs_hb_position *positions = obs_hb.positions(buffer, &position_count);
        size_t cost = (size_t)bytes + 1 + (size_t)count * sizeof(struct obs_shaped_glyph);
        if (!infos || !positions || count != position_count || cost > OBS_SHAPE_BUDGET) {
            obs_hb.buffer_destroy(buffer); obs_hb.font_destroy(font);
            OBS_SHAPE_UNLOCK(); return -1;
        }
        char *saved = malloc((size_t)bytes + 1);
        struct obs_shaped_glyph *glyphs = count ? malloc((size_t)count * sizeof(*glyphs)) : NULL;
        if (!saved || (count && !glyphs)) {
            free(saved); free(glyphs);
            obs_hb.buffer_destroy(buffer); obs_hb.font_destroy(font);
            OBS_SHAPE_UNLOCK(); return -1;
        }
        memcpy(saved, text, (size_t)bytes); saved[bytes] = '\0';
        for (unsigned i = 0; i < count; ++i) {
            glyphs[i] = (struct obs_shaped_glyph){infos[i].glyph, infos[i].cluster,
                positions[i].ax, positions[i].ay, positions[i].ox, positions[i].oy};
        }
        obs_hb.buffer_destroy(buffer); obs_hb.font_destroy(font);
        obs_shape_drop(entry);
        if (obs_shape_bytes + cost > OBS_SHAPE_BUDGET) {
            for (unsigned i = 0; i < OBS_SHAPE_SLOTS; ++i) obs_shape_drop(&obs_shape_cache[i]);
        }
        *entry = (struct obs_shape_cache_entry){face, hash, (size_t)bytes, count, saved, glyphs};
        obs_shape_bytes += cost;
    }
    int64_t result = (int64_t)entry->count;
    if (output) {
        if (capacity < result) result = -result;
        else if (entry->count) memcpy(output, entry->glyphs, entry->count * sizeof(*output));
    }
    OBS_SHAPE_UNLOCK();
    return result;
}
