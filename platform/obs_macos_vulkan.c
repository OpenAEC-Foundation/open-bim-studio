// SPDX-License-Identifier: MPL-2.0
// Enable portability enumeration in the Vulkan loader for MoltenVK.
#include <vulkan/vulkan.h>
#include <stdlib.h>
#include <string.h>

VkResult obs_create_instance(const VkInstanceCreateInfo *input,
                             const VkAllocationCallbacks *allocator, VkInstance *instance) {
    VkInstanceCreateInfo info = *input;
    const char **names = calloc(info.enabledExtensionCount + 1, sizeof(*names));
    if (!names) return VK_ERROR_OUT_OF_HOST_MEMORY;
    for (uint32_t i = 0; i < info.enabledExtensionCount; ++i)
        names[i] = info.ppEnabledExtensionNames[i];
    names[info.enabledExtensionCount++] = VK_KHR_PORTABILITY_ENUMERATION_EXTENSION_NAME;
    info.ppEnabledExtensionNames = names;
    info.flags |= VK_INSTANCE_CREATE_ENUMERATE_PORTABILITY_BIT_KHR;
    VkResult result = vkCreateInstance(&info, allocator, instance);
    free(names);
    return result;
}

VkResult obs_create_device(VkPhysicalDevice physical, const VkDeviceCreateInfo *input,
                           const VkAllocationCallbacks *allocator, VkDevice *device) {
    VkDeviceCreateInfo info = *input;
    uint32_t count = 0;
    VkResult status = vkEnumerateDeviceExtensionProperties(physical, NULL, &count, NULL);
    if (status != VK_SUCCESS) return status;
    VkExtensionProperties *available = calloc(count + 1, sizeof(*available));
    if (!available) return VK_ERROR_OUT_OF_HOST_MEMORY;
    status = vkEnumerateDeviceExtensionProperties(physical, NULL, &count, available);
    int portability = 0;
    if (status == VK_SUCCESS) {
        for (uint32_t i = 0; i < count; ++i)
            portability |= strcmp(available[i].extensionName, "VK_KHR_portability_subset") == 0;
    }
    free(available);
    if (status != VK_SUCCESS) return status;
    if (!portability) return vkCreateDevice(physical, input, allocator, device);
    const char **names = calloc(info.enabledExtensionCount + 1, sizeof(*names));
    if (!names) return VK_ERROR_OUT_OF_HOST_MEMORY;
    for (uint32_t i = 0; i < info.enabledExtensionCount; ++i)
        names[i] = info.ppEnabledExtensionNames[i];
    names[info.enabledExtensionCount++] = "VK_KHR_portability_subset";
    info.ppEnabledExtensionNames = names;
    status = vkCreateDevice(physical, &info, allocator, device);
    free(names);
    return status;
}
