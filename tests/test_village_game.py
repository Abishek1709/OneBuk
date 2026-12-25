"""
Unit & Integration Tests for OneBuk Clash of Clans-Style Cognitive Village
==========================================================================
Validates:
  1. Default village state seeding (10 buildings, 4 residents, Level 21 resources).
  2. Recruiting new custom specialist villagers and assigned coordinate mapping.
  3. Building upgrade mechanics (resource deduction, level increment, cost scaling).
  4. Passive resource harvesting (Mastery Spark & Knowledge Gold collections).
  5. Villager retirement/dismissal.
  6. FastAPI REST endpoints (/api/village/game/*) integration and error handling.
"""

import pytest
from fastapi.testclient import TestClient
from backend.core.village_game import (
    village_game,
    VillageGameEngine,
    VillagerRecruitRequest,
    BuildingUpgradeRequest,
)
from backend.main import app


@pytest.fixture(autouse=True)
def reset_village_fixture():
    village_game.reset_defaults()
    yield
    village_game.reset_defaults()


def test_village_initial_state_seeding():
    """Verify that the cognitive village initializes with 10 buildings, 4 default residents, and resources."""
    state = village_game.get_village_state()

    assert "resources" in state
    assert "buildings" in state
    assert "residents" in state
    assert state["active_builders"] >= 4
    assert state["max_builders"] >= 4
    assert isinstance(state["primed_topic"], str) and len(state["primed_topic"]) > 0

    resources = state["resources"]
    assert resources["level"] == 21
    assert resources["gold"] > 0
    assert resources["mastery_spark"] > 0
    assert resources["gems"] == 188

    # Verify 10 default buildings
    buildings = state["buildings"]
    assert len(buildings) == 10
    building_types = {b["building_type"] for b in buildings}
    expected_types = {
        "town_hall", "observatory", "archive", "spark_battery",
        "gold_vault", "simulation_lab", "diagnostic_forge",
        "arena_camp", "hardware_shed", "cottage"
    }
    assert expected_types.issubset(building_types)

    # Verify default residents
    residents = state["residents"]
    assert len(residents) >= 4
    resident_names = [r["name"] for r in residents]
    assert "Bramble Mascot" in resident_names
    assert "Scholar Elena" in resident_names


def test_recruit_villager_and_coordinate_assignment():
    """Verify recruiting a new villager places them near the assigned building with role and quip."""
    initial_state = village_game.get_village_state()
    initial_residents_count = len(initial_state["residents"])
    initial_xp = initial_state["resources"]["xp"]

    req = VillagerRecruitRequest(
        name="Galileo Galilei",
        role="Physics Explorer",
        assigned_building_id=6,  # Simulation Physics Lab at (4, 2)
        color="#9B59B6"
    )
    result = village_game.recruit_villager(req)

    assert result["status"] == "success"
    assert result["name"] == "Galileo Galilei"
    assert result["role"] == "Physics Explorer"
    villager_id = result["villager_id"]
    assert isinstance(villager_id, int)

    # Inspect state
    new_state = village_game.get_village_state()
    assert len(new_state["residents"]) == initial_residents_count + 1
    assert new_state["resources"]["xp"] == initial_xp + 150

    galileo = next(r for r in new_state["residents"] if r["id"] == villager_id)
    assert galileo["name"] == "Galileo Galilei"
    assert galileo["assigned_building_id"] == 6
    assert galileo["current_x"] == 4.0
    assert galileo["current_y"] == 2.0
    assert "refractive index" in galileo["speech_quip"].lower()


def test_collect_passive_resources():
    """Verify harvesting passive Gold and Mastery Sparks increments resource banks."""
    before_state = village_game.get_village_state()
    gold_before = before_state["resources"]["gold"]
    spark_before = before_state["resources"]["mastery_spark"]

    harvest = village_game.collect_resources()
    assert harvest["status"] == "success"
    assert harvest["collected_gold"] >= 200
    assert harvest["collected_spark"] >= 100
    assert harvest["current_gold"] >= gold_before
    assert harvest["current_spark"] >= spark_before

    after_state = village_game.get_village_state()
    assert after_state["resources"]["gold"] == min(
        after_state["resources"]["gold_capacity"],
        gold_before + harvest["collected_gold"]
    )


def test_upgrade_building_success_and_scaling():
    """Verify upgrading a building deducts resources, increments level, and scales next upgrade cost."""
    state = village_game.get_village_state()
    cottage = next(b for b in state["buildings"] if b["building_type"] == "cottage")
    cottage_id = cottage["id"]
    initial_level = cottage["level"]
    gold_cost = cottage["upgrade_cost_gold"]
    spark_cost = cottage["upgrade_cost_spark"]

    gold_before = state["resources"]["gold"]
    spark_before = state["resources"]["mastery_spark"]
    xp_before = state["resources"]["xp"]

    res = village_game.upgrade_building(cottage_id)
    assert res["status"] == "success"
    assert res["new_level"] == initial_level + 1

    after_state = village_game.get_village_state()
    updated_cottage = next(b for b in after_state["buildings"] if b["id"] == cottage_id)
    assert updated_cottage["level"] == initial_level + 1
    assert updated_cottage["upgrade_cost_gold"] == int(gold_cost * 1.5)
    assert updated_cottage["upgrade_cost_spark"] == int(spark_cost * 1.5)

    assert after_state["resources"]["gold"] == gold_before - gold_cost
    assert after_state["resources"]["mastery_spark"] == spark_before - spark_cost
    assert after_state["resources"]["xp"] == xp_before + 300


def test_upgrade_building_invalid_id():
    """Verify upgrading a non-existent building raises ValueError."""
    with pytest.raises(ValueError, match="Building 9999 not found"):
        village_game.upgrade_building(9999)


def test_dismiss_villager():
    """Verify that dismissing a villager deletes them from the roster."""
    req = VillagerRecruitRequest(
        name="Temporary Apprentice",
        role="Spark Harvester",
        assigned_building_id=4,
        color="#2ECC71"
    )
    result = village_game.recruit_villager(req)
    vid = result["villager_id"]

    state_before = village_game.get_village_state()
    assert any(r["id"] == vid for r in state_before["residents"])

    dismiss_res = village_game.dismiss_villager(vid)
    assert dismiss_res["status"] == "success"
    assert dismiss_res["villager_id"] == vid

    state_after = village_game.get_village_state()
    assert not any(r["id"] == vid for r in state_after["residents"])


def test_fastapi_village_game_endpoints():
    """Integration test for all /api/village/game/* FastAPI routes."""
    client = TestClient(app)

    # 1. GET /api/village/game/state
    res = client.get("/api/village/game/state")
    assert res.status_code == 200
    data = res.json()
    assert "resources" in data
    assert "buildings" in data
    assert "residents" in data
    assert len(data["buildings"]) == 10

    # 2. POST /api/village/game/recruit
    recruit_payload = {
        "name": "Marie Curie",
        "role": "Diagnostic Detective",
        "assigned_building_id": 7,
        "color": "#E74C3C"
    }
    rec_res = client.post("/api/village/game/recruit", json=recruit_payload)
    assert rec_res.status_code == 200
    rec_data = rec_res.json()
    assert rec_data["status"] == "success"
    assert rec_data["name"] == "Marie Curie"
    curie_id = rec_data["villager_id"]

    # 3. POST /api/village/game/collect
    col_res = client.post("/api/village/game/collect")
    assert col_res.status_code == 200
    col_data = col_res.json()
    assert col_data["status"] == "success"
    assert col_data["collected_gold"] >= 200

    # 4. POST /api/village/game/upgrade (valid)
    up_res = client.post("/api/village/game/upgrade", json={"building_id": 9})
    assert up_res.status_code == 200
    up_data = up_res.json()
    assert up_data["status"] == "success"
    assert up_data["building_id"] == 9

    # 5. POST /api/village/game/upgrade (invalid building ID)
    up_fail_res = client.post("/api/village/game/upgrade", json={"building_id": 88888})
    assert up_fail_res.status_code == 400
    assert "Building 88888 not found" in up_fail_res.json()["detail"]

    # 6. DELETE /api/village/game/villager/{id}
    del_res = client.delete(f"/api/village/game/villager/{curie_id}")
    assert del_res.status_code == 200
    del_data = del_res.json()
    assert del_data["status"] == "success"
