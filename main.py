import json
import math
import os
from pathlib import Path


def project_growth(game):
    visits = game.get("visits", 0)
    age = game.get("days_since_release", 10_000)
    series = [max(0, int(value)) for value in (game.get("daily_visits") or [])]
    observations = [(day, math.log(count)) for day, count in enumerate(series) if count > 0]
    if visits >= 25_000 or age > 60 or len(observations) < 3:
        return None

    size = len(observations)
    mean_day = sum(day for day, _ in observations) / size
    mean_log = sum(value for _, value in observations) / size
    spread = sum((day - mean_day) ** 2 for day, _ in observations)
    if spread == 0:
        return None
    slope = sum((day - mean_day) * (value - mean_log) for day, value in observations) / spread
    intercept = mean_log - slope * mean_day
    error = math.sqrt(sum((value - intercept - slope * day) ** 2 for day, value in observations) / size)

    adjacent = [(left, right) for left, right in zip(series, series[1:]) if left > 0 and right > 0]
    rising_share = sum(right > left for left, right in adjacent) / len(adjacent) if adjacent else 0.0
    if error > 0.55 or rising_share < 0.60:
        return None

    daily_rate = min(slope, 0.25)
    forecast = sum(math.exp(intercept + daily_rate * (len(series) + offset)) for offset in range(30))
    estimate = visits + forecast
    favorite_rate = game.get("favorites", 0) / max(visits, 1)
    session_minutes = game.get("avg_session_min", 0)
    quality = min(1.35, max(0.45, (favorite_rate / 0.06) ** 0.55))
    quality *= min(1.30, max(0.55, (session_minutes / 14.0) ** 0.35))
    if age <= 6:
        latest = series[-1] if series else 0
        if latest < 300:
            quality *= 0.48
        elif latest < 1_500:
            quality *= 1.15
        else:
            quality *= 0.60
    return estimate * quality


def rank_games(games):
    ratios = []
    for game in games:
        days = [max(0, int(value)) for value in (game.get("daily_visits") or [])]
        if len(days) < 9:
            continue
        recent = sum(days[-3:])
        earlier = sum(days[-9:-6])
        if earlier > 0:
            ratios.append(recent / earlier)
    if ratios:
        # A quiet week is a broad market signal: many eligible games cool at
        # once, even when breakout outliers keep the median ratio elevated.
        falling_share = sum(ratio < 1.0 for ratio in ratios) / len(ratios)
        if falling_share >= 0.65:
            return []

    estimates = []
    for game in games:
        score = project_growth(game)
        if score is not None and score >= 200_000:
            estimates.append((score, game.get("id", "")))
    estimates.sort(key=lambda candidate: (-candidate[0], candidate[1]))
    return [game_id for _, game_id in estimates[:10]]


def main():
    input_dir = Path(os.environ.get("MAKEFUN_INPUT_DIR", "/input"))
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    inputs = sorted(input_dir.glob("*.in"))
    if not inputs:
        return
    source = inputs[0]
    snapshot = json.loads(source.read_text(encoding="utf-8"))
    answer = {"ranked": rank_games(snapshot.get("games", []))}
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / (source.stem + ".out")
    destination.write_text(json.dumps(answer, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    main()
