/* RS Reader bridge for lwext4. GPL-2.0-only; see LICENSE. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <ext4.h>
#include <ext4_errno.h>
#include <ext4_blockdev.h>

#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define EXT4_DEVICE_NAME "rsreader_img"
#define EXT4_MOUNT_POINT "/rsreader/"
#define SECTOR_SIZE 512u
#define COPY_CHUNK (1024u * 1024u)

static const wchar_t *g_image_path;
static uint64_t g_part_offset;
static uint64_t g_part_size;
static HANDLE g_image = INVALID_HANDLE_VALUE;

static int image_open(struct ext4_blockdev *bdev);
static int image_read(struct ext4_blockdev *bdev, void *buffer,
                      uint64_t block, uint32_t count);
static int image_write(struct ext4_blockdev *bdev, const void *buffer,
                       uint64_t block, uint32_t count);
static int image_close(struct ext4_blockdev *bdev);

EXT4_BLOCKDEV_STATIC_INSTANCE(rsreader_image, SECTOR_SIZE, 0,
                              image_open, image_read, image_write,
                              image_close, 0, 0);

static int seek_image(uint64_t byte_offset)
{
    LARGE_INTEGER position;
    position.QuadPart = (LONGLONG)byte_offset;
    return SetFilePointerEx(g_image, position, NULL, FILE_BEGIN) ? EOK : EIO;
}

static int check_range(struct ext4_blockdev *bdev, uint64_t block,
                       uint32_t count)
{
    uint64_t first = bdev->part_offset / SECTOR_SIZE;
    uint64_t end = (bdev->part_offset + bdev->part_size) / SECTOR_SIZE;
    if (block < first || block > end || (uint64_t)count > end - block)
        return EINVAL;
    return EOK;
}

static int image_open(struct ext4_blockdev *bdev)
{
    LARGE_INTEGER file_size;
    uint64_t available;

    if (!g_image_path || g_part_offset % SECTOR_SIZE)
        return EINVAL;
    g_image = CreateFileW(g_image_path, GENERIC_READ | GENERIC_WRITE,
                          FILE_SHARE_READ, NULL, OPEN_EXISTING,
                          FILE_ATTRIBUTE_NORMAL, NULL);
    if (g_image == INVALID_HANDLE_VALUE)
        return EACCES;
    if (!GetFileSizeEx(g_image, &file_size) || file_size.QuadPart < 0) {
        CloseHandle(g_image);
        g_image = INVALID_HANDLE_VALUE;
        return EIO;
    }
    available = (uint64_t)file_size.QuadPart;
    if (g_part_offset > available) {
        CloseHandle(g_image);
        g_image = INVALID_HANDLE_VALUE;
        return EINVAL;
    }
    if (!g_part_size)
        g_part_size = available - g_part_offset;
    if (g_part_size > available - g_part_offset ||
        g_part_size < SECTOR_SIZE || g_part_size % SECTOR_SIZE) {
        CloseHandle(g_image);
        g_image = INVALID_HANDLE_VALUE;
        return EINVAL;
    }
    bdev->part_offset = g_part_offset;
    bdev->part_size = g_part_size;
    bdev->bdif->ph_bcnt = available / SECTOR_SIZE;
    return EOK;
}

static int image_read(struct ext4_blockdev *bdev, void *buffer,
                      uint64_t block, uint32_t count)
{
    DWORD done = 0;
    uint32_t bytes = count * SECTOR_SIZE;
    int rc = check_range(bdev, block, count);
    if (rc != EOK || !count)
        return rc;
    rc = seek_image(block * SECTOR_SIZE);
    if (rc != EOK)
        return rc;
    if (!ReadFile(g_image, buffer, bytes, &done, NULL) || done != bytes)
        return EIO;
    return EOK;
}

static int image_write(struct ext4_blockdev *bdev, const void *buffer,
                       uint64_t block, uint32_t count)
{
    DWORD done = 0;
    uint32_t bytes = count * SECTOR_SIZE;
    int rc = check_range(bdev, block, count);
    if (rc != EOK || !count)
        return rc;
    rc = seek_image(block * SECTOR_SIZE);
    if (rc != EOK)
        return rc;
    if (!WriteFile(g_image, buffer, bytes, &done, NULL) || done != bytes)
        return EIO;
    return EOK;
}

static int image_close(struct ext4_blockdev *bdev)
{
    int rc = EOK;
    (void)bdev;
    if (g_image != INVALID_HANDLE_VALUE) {
        if (!FlushFileBuffers(g_image))
            rc = EIO;
        if (!CloseHandle(g_image) && rc == EOK)
            rc = EIO;
        g_image = INVALID_HANDLE_VALUE;
    }
    return rc;
}

static int copy_into_ext4(const wchar_t *source, const char *target)
{
    FILE *input = NULL;
    ext4_file output;
    unsigned char *buffer = NULL;
    size_t bytes_read;
    size_t bytes_written;
    int rc;
    int registered = 0;
    int mounted = 0;
    int journal_started = 0;
    int cache_enabled = 0;
    int output_open = 0;
    int file_created = 0;

    input = _wfopen(source, L"rb");
    if (!input)
        return EACCES;
    buffer = (unsigned char *)malloc(COPY_CHUNK);
    if (!buffer) {
        fclose(input);
        return ENOMEM;
    }

    rc = ext4_device_register(&rsreader_image, EXT4_DEVICE_NAME);
    if (rc != EOK)
        goto cleanup;
    registered = 1;

    rc = ext4_mount(EXT4_DEVICE_NAME, EXT4_MOUNT_POINT, false);
    if (rc != EOK)
        goto cleanup;
    mounted = 1;

    rc = ext4_recover(EXT4_MOUNT_POINT);
    if (rc != EOK)
        goto cleanup;
    rc = ext4_journal_start(EXT4_MOUNT_POINT);
    if (rc != EOK)
        goto cleanup;
    journal_started = 1;

    rc = ext4_cache_write_back(EXT4_MOUNT_POINT, true);
    if (rc != EOK)
        goto cleanup;
    cache_enabled = 1;

    rc = ext4_inode_exist(target, EXT4_DE_REG_FILE);
    if (rc == EOK) {
        rc = EEXIST;
        goto cleanup;
    } else if (rc != ENOENT) {
        goto cleanup;
    }

    rc = ext4_fopen(&output, target, "wb");
    if (rc != EOK)
        goto cleanup;
    output_open = 1;
    file_created = 1;

    while ((bytes_read = fread(buffer, 1, COPY_CHUNK, input)) > 0) {
        rc = ext4_fwrite(&output, buffer, bytes_read, &bytes_written);
        if (rc != EOK)
            goto cleanup;
        if (bytes_written != bytes_read) {
            rc = EIO;
            goto cleanup;
        }
    }
    if (ferror(input)) {
        rc = EIO;
        goto cleanup;
    }
    rc = EOK;

cleanup:
    if (output_open) {
        int close_rc = ext4_fclose(&output);
        if (rc == EOK && close_rc != EOK)
            rc = close_rc;
    }
    if (rc != EOK && file_created) {
        int remove_rc = ext4_fremove(target);
        (void)remove_rc;
    }
    if (cache_enabled) {
        int cache_rc = ext4_cache_write_back(EXT4_MOUNT_POINT, false);
        if (rc == EOK && cache_rc != EOK)
            rc = cache_rc;
    }
    if (journal_started) {
        int journal_rc = ext4_journal_stop(EXT4_MOUNT_POINT);
        if (rc == EOK && journal_rc != EOK)
            rc = journal_rc;
    }
    if (mounted) {
        int unmount_rc = ext4_umount(EXT4_MOUNT_POINT);
        if (rc == EOK && unmount_rc != EOK)
            rc = unmount_rc;
    }
    if (registered) {
        int unregister_rc = ext4_device_unregister(EXT4_DEVICE_NAME);
        if (rc == EOK && unregister_rc != EOK)
            rc = unregister_rc;
    }
    free(buffer);
    fclose(input);
    return rc;
}

__declspec(dllexport)
int rsreader_ext4_write_file(const wchar_t *image_path,
                             uint64_t partition_offset,
                             uint64_t partition_size,
                             const char *target_path,
                             const wchar_t *source_path)
{
    size_t target_len;
    char mounted_target[1200];
    int mounted_len;
    if (!image_path || !source_path || !target_path)
        return EINVAL;
    target_len = strlen(target_path);
    if (!target_len || target_len > 1024 || target_path[0] != '/' ||
        target_path[target_len - 1] == '/' || strstr(target_path, "..") ||
        strchr(target_path, '\\'))
        return EINVAL;
    mounted_len = snprintf(mounted_target, sizeof(mounted_target), "%s%s",
                           EXT4_MOUNT_POINT, target_path + 1);
    if (mounted_len < 0 || (size_t)mounted_len >= sizeof(mounted_target))
        return ENAMETOOLONG;
    g_image_path = image_path;
    g_part_offset = partition_offset;
    g_part_size = partition_size;
    return copy_into_ext4(source_path, mounted_target);
}
