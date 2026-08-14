// mock_sai_backend.h
//
// HONESTY NOTE: This is a MOCK SAI backend, not a real switch driver.
// It implements the *real, unmodified* function signatures and attribute IDs
// from the upstream opencomputeproject/SAI headers (sai/include/upstream/),
// so the harness in sai_harness.cpp is writing genuine SAI-API-shaped code —
// but object creation, attribute get/set, and removal are all backed by an
// in-memory table here, not a real ASIC or a real SAI-VS process (which would
// require the full sonic-sairedis stack + libsai + a running SAI-VS backend).
//
// This is the "SAI development" component your project spec asked for:
// programming against the SAI abstraction, with attribute-based APIs,
// return-code handling, and object lifecycle logging — clearly marked as a
// simulation layer per the project's own honesty rules.

#pragma once

#include <cstdint>
#include <cstdio>
#include <map>
#include <string>
#include <vector>

extern "C" {
#include "upstream/sai.h"
#include "upstream/saiswitch.h"
#include "upstream/saiport.h"
#include "upstream/saivlan.h"
}

namespace mocksai {

struct ObjectRecord {
    sai_object_id_t id;
    sai_object_type_t type;
    std::string label;  // human-readable, for lifecycle logging only
};

class MockSwitch {
public:
    static MockSwitch &instance() {
        static MockSwitch inst;
        return inst;
    }

    sai_object_id_t create_object(sai_object_type_t type, const std::string &label) {
        sai_object_id_t id = next_id_++;
        table_[id] = ObjectRecord{id, type, label};
        log("CREATE", type, id, label);
        return id;
    }

    sai_status_t remove_object(sai_object_id_t id) {
        auto it = table_.find(id);
        if (it == table_.end()) {
            log("REMOVE-FAIL(not found)", SAI_OBJECT_TYPE_NULL, id, "");
            return SAI_STATUS_ITEM_NOT_FOUND;
        }
        log("REMOVE", it->second.type, id, it->second.label);
        table_.erase(it);
        return SAI_STATUS_SUCCESS;
    }

    bool exists(sai_object_id_t id) const { return table_.count(id) > 0; }

    size_t count_of_type(sai_object_type_t type) const {
        size_t n = 0;
        for (const auto &[id, rec] : table_) {
            if (rec.type == type) n++;
        }
        return n;
    }

    size_t total_objects() const { return table_.size(); }

private:
    MockSwitch() = default;
    sai_object_id_t next_id_ = 1;
    std::map<sai_object_id_t, ObjectRecord> table_;

    void log(const char *action, sai_object_type_t type, sai_object_id_t id, const std::string &label) {
        std::printf("[SAI-MOCK] %-24s type=%-4d id=%-6llu %s\n",
                    action, static_cast<int>(type),
                    static_cast<unsigned long long>(id), label.c_str());
    }
};

// --- Real SAI function-pointer-shaped implementations ---

inline sai_status_t mock_create_switch(sai_object_id_t *switch_id, uint32_t attr_count,
                                        const sai_attribute_t *attr_list) {
    (void)attr_count;
    (void)attr_list;
    *switch_id = MockSwitch::instance().create_object(SAI_OBJECT_TYPE_SWITCH, "switch0");
    return SAI_STATUS_SUCCESS;
}

inline sai_status_t mock_remove_switch(sai_object_id_t switch_id) {
    return MockSwitch::instance().remove_object(switch_id);
}

inline sai_status_t mock_create_port(sai_object_id_t *port_id, sai_object_id_t switch_id,
                                      uint32_t attr_count, const sai_attribute_t *attr_list) {
    (void)switch_id;
    (void)attr_count;
    (void)attr_list;
    *port_id = MockSwitch::instance().create_object(SAI_OBJECT_TYPE_PORT, "port");
    return SAI_STATUS_SUCCESS;
}

inline sai_status_t mock_remove_port(sai_object_id_t port_id) {
    return MockSwitch::instance().remove_object(port_id);
}

inline sai_status_t mock_create_vlan(sai_object_id_t *vlan_id, sai_object_id_t switch_id,
                                      uint32_t attr_count, const sai_attribute_t *attr_list) {
    (void)switch_id;
    std::string label = "vlan";
    for (uint32_t i = 0; i < attr_count; i++) {
        if (attr_list[i].id == SAI_VLAN_ATTR_VLAN_ID) {
            label += "(vid=" + std::to_string(attr_list[i].value.u16) + ")";
        }
    }
    *vlan_id = MockSwitch::instance().create_object(SAI_OBJECT_TYPE_VLAN, label);
    return SAI_STATUS_SUCCESS;
}

inline sai_status_t mock_remove_vlan(sai_object_id_t vlan_id) {
    return MockSwitch::instance().remove_object(vlan_id);
}

}  // namespace mocksai
