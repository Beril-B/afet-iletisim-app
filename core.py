"""Core calculations for the disaster communication recovery demo."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


REQUIRED_COLUMNS = {
    "station_id",
    "district",
    "latitude",
    "longitude",
    "population",
    "critical_facilities",
    "damage_level",
    "repair_hours",
    "alternative_coverage_pct",
    "travel_time_min",
    "road_risk",
    "report_order",
}


SCENARIOS = {
    "Hafif hasar": {"damage": 0.85, "repair": 0.85, "travel": 0.90},
    "Orta hasar": {"damage": 1.00, "repair": 1.00, "travel": 1.00},
    "Ağır hasar": {"damage": 1.20, "repair": 1.25, "travel": 1.15},
}


METHODS = (
    "Akıllı öncelik",
    "En yakın istasyon",
    "Arıza bildirim sırası",
    "Sabit öncelik",
)


@dataclass(frozen=True)
class Weights:
    population: float = 0.30
    critical: float = 0.25
    damage: float = 0.15
    coverage_gap: float = 0.15
    quick_repair: float = 0.05
    accessibility: float = 0.10


def validate_data(data: pd.DataFrame) -> None:
    missing = REQUIRED_COLUMNS.difference(data.columns)
    if missing:
        raise ValueError("Eksik sütunlar: " + ", ".join(sorted(missing)))
    if data.empty:
        raise ValueError("Veri seti boş olamaz.")


def _normalize(values: pd.Series) -> pd.Series:
    values = pd.to_numeric(values, errors="coerce").fillna(0.0).astype(float)
    spread = values.max() - values.min()
    if spread == 0:
        return pd.Series(0.5, index=values.index)
    return (values - values.min()) / spread


def prepare_scenario(
    data: pd.DataFrame,
    scenario: str,
    road_closure_pct: int,
    weights: Weights | None = None,
) -> pd.DataFrame:
    """Apply scenario assumptions and calculate a transparent priority score."""
    validate_data(data)
    if scenario not in SCENARIOS:
        raise ValueError(f"Bilinmeyen senaryo: {scenario}")
    if not 0 <= road_closure_pct <= 80:
        raise ValueError("Yol kapanma oranı 0 ile 80 arasında olmalıdır.")

    w = weights or Weights()
    total_weight = sum(w.__dict__.values())
    if abs(total_weight - 1.0) > 1e-9:
        raise ValueError("Öncelik ağırlıklarının toplamı 1 olmalıdır.")

    factors = SCENARIOS[scenario]
    result = data.copy()
    closure = road_closure_pct / 100

    result["adjusted_damage"] = (
        pd.to_numeric(result["damage_level"], errors="coerce").fillna(1)
        * factors["damage"]
    ).clip(1, 5)
    result["adjusted_repair_hours"] = (
        pd.to_numeric(result["repair_hours"], errors="coerce").fillna(1)
        * factors["repair"]
    ).clip(lower=0.25)
    result["accessibility"] = (
        1
        - closure
        * pd.to_numeric(result["road_risk"], errors="coerce").fillna(0.5)
    ).clip(0.15, 1.0)
    result["adjusted_travel_min"] = (
        pd.to_numeric(result["travel_time_min"], errors="coerce").fillna(0)
        * factors["travel"]
        / result["accessibility"]
    )

    pop = _normalize(result["population"])
    critical = _normalize(result["critical_facilities"])
    damage = _normalize(result["adjusted_damage"])
    coverage_gap = 1 - (
        pd.to_numeric(result["alternative_coverage_pct"], errors="coerce")
        .fillna(0)
        .clip(0, 100)
        / 100
    )
    quick_repair = 1 - _normalize(result["adjusted_repair_hours"])

    result["priority_score"] = 100 * (
        w.population * pop
        + w.critical * critical
        + w.damage * damage
        + w.coverage_gap * coverage_gap
        + w.quick_repair * quick_repair
        + w.accessibility * result["accessibility"]
    )
    return result


def _ordered_stations(data: pd.DataFrame, method: str) -> pd.DataFrame:
    if method == "Akıllı öncelik":
        return data.sort_values(
            ["priority_score", "population"], ascending=[False, False]
        )
    if method == "En yakın istasyon":
        return data.sort_values(
            ["adjusted_travel_min", "priority_score"], ascending=[True, False]
        )
    if method == "Arıza bildirim sırası":
        return data.sort_values(["report_order", "station_id"])
    if method == "Sabit öncelik":
        return data.sort_values(
            ["critical_facilities", "population"], ascending=[False, False]
        )
    raise ValueError(f"Bilinmeyen yöntem: {method}")


def create_schedule(data: pd.DataFrame, team_count: int, method: str) -> pd.DataFrame:
    """Create a quick, deterministic multi-team schedule using list scheduling."""
    if team_count < 1:
        raise ValueError("En az bir ekip gerekir.")
    if method not in METHODS:
        raise ValueError(f"Bilinmeyen yöntem: {method}")

    ordered = _ordered_stations(data, method)
    teams = {
        team: {"available": 0.0, "workload": 0.0, "route": 0}
        for team in range(1, team_count + 1)
    }
    rows: list[dict] = []

    for _, station in ordered.iterrows():
        travel_hours = float(station["adjusted_travel_min"]) / 60
        repair_hours = float(station["adjusted_repair_hours"])

        team = min(
            teams,
            key=lambda t: (
                teams[t]["available"] + travel_hours + repair_hours,
                teams[t]["available"],
                t,
            ),
        )
        start = teams[team]["available"] + travel_hours
        completion = start + repair_hours
        teams[team]["available"] = completion
        teams[team]["workload"] += travel_hours + repair_hours
        teams[team]["route"] += 1

        row = station.to_dict()
        row.update(
            {
                "team": f"Ekip {team}",
                "route_order": int(teams[team]["route"]),
                "start_hour": start,
                "completion_hour": completion,
                "task_hours": travel_hours + repair_hours,
            }
        )
        rows.append(row)

    return pd.DataFrame(rows).sort_values(["team", "route_order"])


def calculate_kpis(schedule: pd.DataFrame) -> dict[str, float]:
    population = pd.to_numeric(schedule["population"], errors="coerce").fillna(0)
    critical = pd.to_numeric(
        schedule["critical_facilities"], errors="coerce"
    ).fillna(0)
    completion = pd.to_numeric(
        schedule["completion_hour"], errors="coerce"
    ).fillna(0)

    total_population = max(float(population.sum()), 1.0)
    total_critical = max(float(critical.sum()), 1.0)
    team_loads = schedule.groupby("team")["task_hours"].sum()

    return {
        "population_weighted_outage": float((population * completion).sum())
        / total_population,
        "critical_recovery": float((critical * completion).sum()) / total_critical,
        "restored_population_8h_pct": 100
        * float(population[completion <= 8].sum())
        / total_population,
        "total_duration": float(completion.max()),
        "workload_gap": float(team_loads.max() - team_loads.min())
        if len(team_loads) > 1
        else 0.0,
    }


def compare_methods(data: pd.DataFrame, team_count: int) -> pd.DataFrame:
    rows = []
    for method in METHODS:
        schedule = create_schedule(data, team_count, method)
        rows.append({"method": method, **calculate_kpis(schedule)})
    return pd.DataFrame(rows)
