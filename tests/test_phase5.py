"""Tests for Phase 5 advanced features: achievements + advanced overlay."""

import pygame
import pytest

from game.achievements import AchievementTracker
from game.statistics import CareerStatistics
from display.advanced_features import AdvancedFeaturesViewer, AdvancedViewMode


@pytest.fixture
def pygame_display():
    pygame.init()
    screen = pygame.display.set_mode((1280, 720))
    yield screen
    pygame.quit()


@pytest.fixture
def temp_achievement_tracker(tmp_path):
    filepath = tmp_path / "achievements.json"
    return AchievementTracker(str(filepath))


@pytest.fixture
def temp_career_stats(tmp_path):
    filepath = tmp_path / "career_stats.json"
    return CareerStatistics(str(filepath))


def test_achievement_tracker_initial_progress(temp_achievement_tracker):
    progress = temp_achievement_tracker.get_progress()
    assert progress["unlocked"] == 0
    assert progress["total"] >= 1


def test_unlock_first_win(temp_achievement_tracker):
    unlocked = temp_achievement_tracker.evaluate_session({
        "hands_won": 1,
        "longest_streak": 0,
        "net_result": 0,
        "total_wagered": 0,
        "best_hand": "",
        "hands_played": 1,
    })
    unlocked_ids = {a.id for a in unlocked}
    assert "first_win" in unlocked_ids


def test_unlock_royal_flush(temp_achievement_tracker):
    unlocked = temp_achievement_tracker.evaluate_session({
        "hands_won": 1,
        "longest_streak": 1,
        "net_result": 100,
        "total_wagered": 50,
        "best_hand": "Royal Flush (4000)",
        "hands_played": 1,
    })
    unlocked_ids = {a.id for a in unlocked}
    assert "royal_flush" in unlocked_ids


def test_achievement_not_unlocked_twice(temp_achievement_tracker):
    payload = {
        "hands_won": 1,
        "longest_streak": 0,
        "net_result": 0,
        "total_wagered": 0,
        "best_hand": "",
        "hands_played": 1,
    }
    first = temp_achievement_tracker.evaluate_session(payload)
    second = temp_achievement_tracker.evaluate_session(payload)
    assert len(first) >= 1
    assert len(second) == 0


def test_achievement_persistence(tmp_path):
    filepath = tmp_path / "achievements.json"
    tracker = AchievementTracker(str(filepath))
    tracker.evaluate_session({
        "hands_won": 1,
        "longest_streak": 3,
        "net_result": 200,
        "total_wagered": 500,
        "best_hand": "Royal Flush (4000)",
        "hands_played": 100,
    })

    tracker2 = AchievementTracker(str(filepath))
    progress = tracker2.get_progress()
    assert progress["unlocked"] >= 1


def test_career_stats_add_session(temp_career_stats):
    ok = temp_career_stats.add_session({
        "variant": "Jacks or Better",
        "hands_played": 10,
        "hands_won": 4,
        "win_rate": "40.0%",
        "total_wagered": 100,
        "total_won": 130,
        "net_result": 30,
        "best_hand": "Straight (20)",
        "longest_streak": 2,
    })
    assert ok
    stats = temp_career_stats.get_lifetime_stats()
    assert stats["total_sessions"] == 1
    assert stats["total_hands"] == 10


def test_advanced_viewer_visibility(pygame_display, temp_career_stats, temp_achievement_tracker):
    viewer = AdvancedFeaturesViewer(pygame_display, temp_career_stats, temp_achievement_tracker)
    assert not viewer.visible
    viewer.show()
    assert viewer.visible
    viewer.hide()
    assert not viewer.visible


def test_advanced_viewer_mode_switch(pygame_display, temp_career_stats, temp_achievement_tracker):
    viewer = AdvancedFeaturesViewer(pygame_display, temp_career_stats, temp_achievement_tracker)
    assert viewer.renderer.mode == AdvancedViewMode.CAREER
    viewer.handle_input(pygame.K_RIGHT)
    assert viewer.renderer.mode == AdvancedViewMode.ACHIEVEMENTS
    viewer.handle_input(pygame.K_RIGHT)
    assert viewer.renderer.mode == AdvancedViewMode.HISTORY
    viewer.handle_input(pygame.K_LEFT)
    assert viewer.renderer.mode == AdvancedViewMode.ACHIEVEMENTS


def test_advanced_viewer_render_no_crash(pygame_display, temp_career_stats, temp_achievement_tracker):
    viewer = AdvancedFeaturesViewer(pygame_display, temp_career_stats, temp_achievement_tracker)
    viewer.show()
    viewer.render()


def test_history_scroll_bounds(pygame_display, temp_career_stats, temp_achievement_tracker):
    for i in range(12):
        temp_career_stats.add_session({
            "variant": "Jacks or Better",
            "hands_played": 5 + i,
            "hands_won": 1,
            "win_rate": "20.0%",
            "total_wagered": 50,
            "total_won": 40,
            "net_result": -10,
            "best_hand": "Two Pair (10)",
            "longest_streak": 1,
        })

    viewer = AdvancedFeaturesViewer(pygame_display, temp_career_stats, temp_achievement_tracker)
    viewer.renderer.set_mode(AdvancedViewMode.HISTORY)

    for _ in range(20):
        viewer.handle_input(pygame.K_DOWN)

    assert viewer.renderer.history_offset >= 0

    for _ in range(20):
        viewer.handle_input(pygame.K_UP)

    assert viewer.renderer.history_offset == 0
