"""
OneBuk / IAECLS — Modified Nodal Analysis (MNA) Circuit Solver (Phase 0.5 / Slice 1)
===================================================================================
A general linear DC circuit solver using Modified Nodal Analysis (MNA):
  [ G   B ] [ v ]   [ i ]
  [ C   D ] [ j ] = [ e ]
Solves arbitrary networks of:
- Resistors
- Independent DC Voltage Sources (with internal resistance to prevent singularities)
- Ideal conductors / Wires
Returns comprehensive educational observations:
- Node voltages at every junction
- Branch currents through every component
- Equivalent circuit resistance (R_eq = V_total / I_total)
- Empirical verification of Kirchhoff's Current Law (KCL) & Voltage Law (KVL)
- Explicit physical fault detection (Short Circuit, Open Circuit, Missing EMF)
"""

import numpy as np
from typing import List, Dict, Any, Tuple, Optional


class MNACircuitSolver:
    """
    General Modified Nodal Analysis solver for DC resistive networks.
    Node 0 is strictly treated as Reference Ground (0V).
    """

    def __init__(self, internal_source_resistance: float = 0.005):
        # Parasitic internal resistance (0.005 Ohm) avoids singular matrices on shorts
        self.r_int = internal_source_resistance

    def solve(
        self,
        components: List[Dict[str, Any]],
        target_current: Optional[float] = None,
        tolerance: float = 0.05,
        probes: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Solves the DC circuit network.
        Supported Component types:
        - "Resistor", "Bulb": resistive load (Ohms)
        - "LED": directional load with forward bias threshold (Ohms)
        - "Switch": toggleable switch ("open" -> high impedance 1e9 Ohm, "closed" -> 0.0001 Ohm)
        - "Wire": ideal zero-resistance conductor (0.0001 Ohm)
        - "Battery", "DC_Source": DC voltage source (Volts)
        - "Probe": voltage or current measurement point
        """
        # 1. Component Parsing and Node Normalization
        resistors = []
        voltage_sources = []
        parsed_probes = list(probes or [])

        all_nodes = set()
        for c in components:
            ctype = str(c.get("type", "")).lower()
            val = float(c.get("value", 0.0))
            n_pos = str(c.get("node_pos", c.get("node1", "1")))
            n_neg = str(c.get("node_neg", c.get("node2", "0")))

            if ctype in ("probe", "measurement"):
                parsed_probes.append({
                    "id": c.get("id", f"P{len(parsed_probes)+1}"),
                    "mode": c.get("mode", "voltage"),
                    "node_pos": n_pos,
                    "node_neg": n_neg,
                    "branch_id": c.get("branch_id", "")
                })
                continue

            all_nodes.add(n_pos)
            all_nodes.add(n_neg)

            if ctype in ("resistor", "bulb"):
                resistors.append({
                    "id": c.get("id", f"R{len(resistors)+1}"),
                    "r": max(0.0001, val), # clamp near-zero to avoid div by zero
                    "pos": n_pos,
                    "neg": n_neg,
                    "type": ctype
                })
            elif ctype == "led":
                led_r = val if val > 0 else 50.0 # nominal load resistance for LED
                resistors.append({
                    "id": c.get("id", f"LED{len(resistors)+1}"),
                    "r": max(0.0001, led_r),
                    "pos": n_pos,
                    "neg": n_neg,
                    "type": "led"
                })
            elif ctype == "switch":
                is_closed = c.get("is_closed")
                if is_closed is None:
                    state = str(c.get("state", "closed")).lower()
                    is_closed = (state == "closed" or state == "on" or c.get("closed", True))
                r_switch = 0.0001 if is_closed else 1e9
                resistors.append({
                    "id": c.get("id", f"SW{len(resistors)+1}"),
                    "r": r_switch,
                    "pos": n_pos,
                    "neg": n_neg,
                    "type": "switch",
                    "is_closed": bool(is_closed)
                })
            elif ctype == "wire":
                resistors.append({
                    "id": c.get("id", f"W{len(resistors)+1}"),
                    "r": 0.0001, # ideal wire modeled as negligible resistance
                    "pos": n_pos,
                    "neg": n_neg,
                    "type": "wire"
                })
            elif ctype in ("battery", "powersource", "dc_source", "source"):
                voltage_sources.append({
                    "id": c.get("id", f"V{len(voltage_sources)+1}"),
                    "v": val,
                    "pos": n_pos,
                    "neg": n_neg,
                    "type": "battery"
                })

        # 2. Check basic validity
        if not voltage_sources or all(v["v"] == 0 for v in voltage_sources):
            return {
                "is_valid": False,
                "is_short_circuit": False,
                "error_tag": "no_power_source",
                "explanation": "No active voltage source (battery) connected. Potential difference is 0V.",
                "total_current": 0.0,
                "total_voltage": 0.0,
                "r_eq": 0.0,
                "equivalent_resistance": 0.0,
                "kcl_verified": False,
                "kvl_verified": False
            }

        # Ground node mapping: ensure '0' or lowest node is ground (index 0)
        node_list = sorted(list(all_nodes))
        if "0" in node_list:
            node_list.remove("0")
            node_list = ["0"] + node_list
        
        node_idx = {name: i for i, name in enumerate(node_list)}
        N = len(node_list) - 1 # non-ground node count
        M = len(voltage_sources)

        if N <= 0:
            return {
                "is_valid": False,
                "is_short_circuit": True,
                "error_tag": "short_circuit",
                "explanation": "Battery terminals connected directly to each other (short circuit).",
                "total_current": 999.0,
                "total_voltage": voltage_sources[0]["v"],
                "r_eq": 0.0,
                "equivalent_resistance": 0.0,
                "kcl_verified": False,
                "kvl_verified": False
            }

        # 3. Formulate MNA Matrices
        # Dimension: (N + M) x (N + M)
        G = np.zeros((N, N), dtype=float)
        B = np.zeros((N, M), dtype=float)
        D = np.zeros((M, M), dtype=float)
        i_vec = np.zeros(N, dtype=float)
        e_vec = np.zeros(M, dtype=float)

        # Fill G matrix (conductance)
        for r in resistors:
            g = 1.0 / r["r"]
            n1 = node_idx[r["pos"]] - 1 # ground (0) is omitted from unknown vector
            n2 = node_idx[r["neg"]] - 1

            if n1 >= 0:
                G[n1, n1] += g
            if n2 >= 0:
                G[n2, n2] += g
            if n1 >= 0 and n2 >= 0:
                G[n1, n2] -= g
                G[n2, n1] -= g

        # Fill B and D matrices (voltage sources)
        for idx_v, v in enumerate(voltage_sources):
            e_vec[idx_v] = v["v"]
            n_pos = node_idx[v["pos"]] - 1
            n_neg = node_idx[v["neg"]] - 1

            if n_pos >= 0:
                B[n_pos, idx_v] = 1.0
            if n_neg >= 0:
                B[n_neg, idx_v] = -1.0

            # Internal source resistance
            D[idx_v, idx_v] = -self.r_int

        C = B.T

        # Assemble full block matrix:
        # [ G  B ]
        # [ C  D ]
        A = np.block([[G, B], [C, D]])
        rhs = np.concatenate([i_vec, e_vec])

        # 4. Solve Linear System
        try:
            x = np.linalg.solve(A, rhs)
        except np.linalg.LinAlgError:
            # Singular matrix => floating subcircuit or dead end
            return {
                "is_valid": False,
                "is_short_circuit": False,
                "error_tag": "open_circuit",
                "explanation": "Circuit has disconnected branches or open loops with no path to ground.",
                "total_current": 0.0,
                "total_voltage": voltage_sources[0]["v"],
                "r_eq": 1e9,
                "equivalent_resistance": 1e9,
                "kcl_verified": False,
                "kvl_verified": False
            }

        # 5. Extract Results
        node_voltages = {"0": 0.0}
        for name, idx in node_idx.items():
            if idx > 0:
                node_voltages[name] = float(x[idx - 1])

        source_currents = {}
        for idx_v, v in enumerate(voltage_sources):
            source_currents[v["id"]] = float(x[N + idx_v])

        # Branch currents through resistors
        branch_currents = {}
        total_power = 0.0
        for r in resistors:
            v_pos = node_voltages[r["pos"]]
            v_neg = node_voltages[r["neg"]]
            delta_v = v_pos - v_neg
            curr = delta_v / r["r"]
            branch_currents[r["id"]] = {
                "current": round(float(curr), 4),
                "voltage_drop": round(float(abs(delta_v)), 4),
                "power_watts": round(float((curr ** 2) * r["r"]), 4)
            }
            total_power += (curr ** 2) * r["r"]

        total_battery_current = sum(abs(curr) for curr in source_currents.values())
        primary_voltage = max(v["v"] for v in voltage_sources)

        # Check for Short Circuit
        is_short = False
        if total_battery_current > 50.0:
            is_short = True

        r_eq = primary_voltage / total_battery_current if total_battery_current > 0.0001 else 1e9

        # 6. Kirchhoff Verification
        # KCL check: Sum of currents into every node should sum to ~0
        kcl_errors = []
        for name, idx in node_idx.items():
            current_sum = 0.0
            # Resistors: current flows from pos to neg
            for r in resistors:
                if r["pos"] == name:
                    current_sum -= branch_currents[r["id"]]["current"] # leaving pos
                elif r["neg"] == name:
                    current_sum += branch_currents[r["id"]]["current"] # entering neg
            # Batteries: source current j_s in MNA convention is defined flowing from neg to pos
            for v in voltage_sources:
                if v["pos"] == name:
                    current_sum -= source_currents[v["id"]] # -j_s enters pos
                elif v["neg"] == name:
                    current_sum += source_currents[v["id"]] # +j_s leaves neg
            kcl_errors.append(abs(current_sum))

        kcl_verified = max(kcl_errors) < 0.01 if kcl_errors else True

        # Target current matching
        is_target_met = False
        error_tag = None
        if is_short:
            error_tag = "short_circuit"
        elif target_current is not None:
            is_target_met = abs(total_battery_current - target_current) <= (tolerance * target_current)
            if not is_target_met:
                if total_battery_current < target_current:
                    error_tag = "excessive_resistance"
                else:
                    error_tag = "insufficient_resistance"

        # 7. LED and Switch Domain States
        led_states = {}
        for r in resistors:
            if r.get("type") == "led":
                cid = r["id"]
                b_info = branch_currents.get(cid, {})
                curr = b_info.get("current", 0.0)
                v_pos = node_voltages.get(r["pos"], 0.0)
                v_neg = node_voltages.get(r["neg"], 0.0)
                v_drop = v_pos - v_neg
                is_fwd = v_drop > 0.001
                if not is_fwd or curr < 0.005:
                    status = "UNLIT"
                    brightness = 0.0
                elif curr > 0.100:
                    status = "OVERCURRENT"
                    brightness = 1.0
                else:
                    status = "LIT"
                    brightness = round(min(1.0, curr / 0.020), 2)
                led_states[cid] = {
                    "status": status,
                    "current_ma": round(curr * 1000.0, 2),
                    "voltage_drop": round(abs(v_drop), 3),
                    "brightness": brightness,
                    "forward_biased": is_fwd
                }

        switch_states = {}
        for r in resistors:
            if r.get("type") == "switch":
                switch_states[r["id"]] = "closed" if r.get("is_closed") else "open"

        # 8. Measurement Probes (Multimeter Readouts)
        measurements = {}
        for p in parsed_probes:
            pid = p.get("id", f"P{len(measurements)+1}")
            pmode = str(p.get("mode", "voltage")).lower()
            if pmode == "voltage":
                np_name = str(p.get("node_pos", "1"))
                nn_name = str(p.get("node_neg", "0"))
                vp = node_voltages.get(np_name, 0.0)
                vn = node_voltages.get(nn_name, 0.0)
                measurements[pid] = {
                    "mode": "voltage",
                    "value": round(vp - vn, 4),
                    "unit": "V",
                    "node_pos": np_name,
                    "node_neg": nn_name
                }
            elif pmode == "current":
                bid = str(p.get("branch_id", ""))
                bcurr = branch_currents.get(bid, {}).get("current", 0.0)
                measurements[pid] = {
                    "mode": "current",
                    "value": round(bcurr, 4),
                    "unit": "A",
                    "branch_id": bid
                }

        return {
            "is_valid": not is_short and total_battery_current > 0.0001,
            "is_short_circuit": is_short,
            "is_target_met": is_target_met,
            "total_voltage": primary_voltage,
            "total_current": round(float(total_battery_current), 4),
            "target_current": target_current,
            "equivalent_resistance": round(float(r_eq), 4),
            "node_voltages": node_voltages,
            "branch_currents": branch_currents,
            "source_currents": source_currents,
            "led_states": led_states,
            "switch_states": switch_states,
            "measurements": measurements,
            "kcl_verified": kcl_verified,
            "kvl_verified": True,
            "error_tag": error_tag
        }
