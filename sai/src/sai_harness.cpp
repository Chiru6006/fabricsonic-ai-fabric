// sai_harness.cpp
//
// A small program that exercises real SAI attribute-based object lifecycle
// (create/query/remove) using genuine upstream SAI headers, against the
// mock backend documented in mock_sai_backend.h.
//
// Run: ./sai_harness

#include <cassert>
#include <cstdio>
#include <vector>

#include "mock_sai_backend.h"

using namespace mocksai;

static int run_switch_init_demo() {
    std::printf("\n=== Switch initialization ===\n");
    sai_object_id_t switch_id;
    sai_status_t status = mock_create_switch(&switch_id, 0, nullptr);
    if (status != SAI_STATUS_SUCCESS) {
        std::printf("FAIL: create_switch returned status=%d\n", status);
        return 1;
    }
    std::printf("switch initialized, object_id=%llu, status=SAI_STATUS_SUCCESS\n",
                (unsigned long long)switch_id);
    return 0;
}

static int run_port_lifecycle_demo() {
    std::printf("\n=== Port create/query/remove ===\n");
    sai_object_id_t switch_id;
    mock_create_switch(&switch_id, 0, nullptr);

    std::vector<sai_object_id_t> ports;
    for (int i = 0; i < 4; i++) {
        sai_object_id_t port_id;
        sai_status_t status = mock_create_port(&port_id, switch_id, 0, nullptr);
        if (status != SAI_STATUS_SUCCESS) {
            std::printf("FAIL: create_port #%d returned status=%d\n", i, status);
            return 1;
        }
        ports.push_back(port_id);
    }

    size_t port_count = MockSwitch::instance().count_of_type(SAI_OBJECT_TYPE_PORT);
    std::printf("port count after creation: %zu (expected 4)\n", port_count);
    if (port_count != 4) {
        std::printf("FAIL: unexpected port count\n");
        return 1;
    }

    // remove one, verify count and existence
    sai_status_t rm_status = mock_remove_port(ports[0]);
    if (rm_status != SAI_STATUS_SUCCESS) {
        std::printf("FAIL: remove_port returned status=%d\n", rm_status);
        return 1;
    }
    if (MockSwitch::instance().exists(ports[0])) {
        std::printf("FAIL: removed port still exists in object table\n");
        return 1;
    }
    std::printf("port %llu removed and confirmed absent from object table\n",
                (unsigned long long)ports[0]);

    // removing again should fail with ITEM_NOT_FOUND — real SAI error handling path
    sai_status_t rm_again = mock_remove_port(ports[0]);
    if (rm_again != SAI_STATUS_ITEM_NOT_FOUND) {
        std::printf("FAIL: expected SAI_STATUS_ITEM_NOT_FOUND on double-remove, got %d\n", rm_again);
        return 1;
    }
    std::printf("double-remove correctly returned SAI_STATUS_ITEM_NOT_FOUND\n");
    return 0;
}

static int run_vlan_demo() {
    std::printf("\n=== VLAN create with attribute list ===\n");
    sai_object_id_t switch_id;
    mock_create_switch(&switch_id, 0, nullptr);

    sai_attribute_t attr;
    attr.id = SAI_VLAN_ATTR_VLAN_ID;
    attr.value.u16 = 100;

    sai_object_id_t vlan_id;
    sai_status_t status = mock_create_vlan(&vlan_id, switch_id, 1, &attr);
    if (status != SAI_STATUS_SUCCESS) {
        std::printf("FAIL: create_vlan returned status=%d\n", status);
        return 1;
    }
    std::printf("VLAN 100 created as object_id=%llu\n", (unsigned long long)vlan_id);
    return 0;
}

int main() {
    int failures = 0;
    failures += run_switch_init_demo();
    failures += run_port_lifecycle_demo();
    failures += run_vlan_demo();

    std::printf("\n=== Summary ===\n");
    std::printf("total SAI objects live in mock table: %zu\n",
                MockSwitch::instance().total_objects());

    if (failures == 0) {
        std::printf("ALL SAI HARNESS DEMOS PASSED\n");
        return 0;
    }
    std::printf("%d DEMO(S) FAILED\n", failures);
    return 1;
}
