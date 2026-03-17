"""
Tests for Phase 3: Player Education System
- Paytable Viewer
- Tutorial System
"""

import pytest
import pygame
from display.paytable_viewer import PaytableViewer, PaytableRenderer, PaytableViewMode
from display.tutorial import Tutorial, TutorialRenderer, TutorialPage
from game.paytables import JacksOrBetterPayTable, DeucesWildPayTable


@pytest.fixture
def pygame_display():
    """Create a pygame display for testing"""
    pygame.init()
    screen = pygame.display.set_mode((1280, 720))
    yield screen
    pygame.quit()


@pytest.fixture
def jacks_paytable():
    """Create a Jacks or Better paytable"""
    return JacksOrBetterPayTable()


@pytest.fixture
def deuces_paytable():
    """Create a Deuces Wild paytable"""
    return DeucesWildPayTable()


class TestPaytableRenderer:
    """Tests for PaytableRenderer"""
    
    def test_renderer_initialization(self, pygame_display, jacks_paytable):
        """Test paytable renderer initializes correctly"""
        renderer = PaytableRenderer(pygame_display, jacks_paytable)
        assert renderer.paytable is jacks_paytable
        assert renderer.mode == PaytableViewMode.SUMMARY
        assert renderer.scroll_offset == 0
    
    def test_set_mode_summary(self, pygame_display, jacks_paytable):
        """Test setting mode to SUMMARY"""
        renderer = PaytableRenderer(pygame_display, jacks_paytable)
        renderer.set_mode(PaytableViewMode.SUMMARY)
        assert renderer.mode == PaytableViewMode.SUMMARY
        assert renderer.scroll_offset == 0  # Reset on mode change
    
    def test_set_mode_detailed(self, pygame_display, jacks_paytable):
        """Test setting mode to DETAILED"""
        renderer = PaytableRenderer(pygame_display, jacks_paytable)
        renderer.set_mode(PaytableViewMode.DETAILED)
        assert renderer.mode == PaytableViewMode.DETAILED
    
    def test_set_mode_odds(self, pygame_display, jacks_paytable):
        """Test setting mode to ODDS"""
        renderer = PaytableRenderer(pygame_display, jacks_paytable)
        renderer.set_mode(PaytableViewMode.ODDS)
        assert renderer.mode == PaytableViewMode.ODDS
    
    def test_set_mode_strategy(self, pygame_display, jacks_paytable):
        """Test setting mode to STRATEGY"""
        renderer = PaytableRenderer(pygame_display, jacks_paytable)
        renderer.set_mode(PaytableViewMode.STRATEGY)
        assert renderer.mode == PaytableViewMode.STRATEGY
    
    def test_scroll_up(self, pygame_display, jacks_paytable):
        """Test scrolling up"""
        renderer = PaytableRenderer(pygame_display, jacks_paytable)
        renderer.scroll_offset = 5
        renderer.scroll_up()
        assert renderer.scroll_offset == 4
    
    def test_scroll_up_minimum(self, pygame_display, jacks_paytable):
        """Test scrolling up at minimum position"""
        renderer = PaytableRenderer(pygame_display, jacks_paytable)
        renderer.scroll_offset = 0
        renderer.scroll_up()
        assert renderer.scroll_offset == 0  # Should not go below 0
    
    def test_scroll_down(self, pygame_display, jacks_paytable):
        """Test scrolling down"""
        renderer = PaytableRenderer(pygame_display, jacks_paytable)
        renderer.scroll_offset = 0
        renderer.scroll_down()
        assert renderer.scroll_offset == 1
    
    def test_render_summary_mode(self, pygame_display, jacks_paytable):
        """Test rendering summary mode does not crash"""
        renderer = PaytableRenderer(pygame_display, jacks_paytable)
        renderer.set_mode(PaytableViewMode.SUMMARY)
        renderer.render()  # Should not raise
    
    def test_render_detailed_mode(self, pygame_display, jacks_paytable):
        """Test rendering detailed mode does not crash"""
        renderer = PaytableRenderer(pygame_display, jacks_paytable)
        renderer.set_mode(PaytableViewMode.DETAILED)
        renderer.render()  # Should not raise
    
    def test_render_odds_mode(self, pygame_display, jacks_paytable):
        """Test rendering odds mode does not crash"""
        renderer = PaytableRenderer(pygame_display, jacks_paytable)
        renderer.set_mode(PaytableViewMode.ODDS)
        renderer.render()  # Should not raise
    
    def test_render_strategy_mode(self, pygame_display, jacks_paytable):
        """Test rendering strategy mode does not crash"""
        renderer = PaytableRenderer(pygame_display, jacks_paytable)
        renderer.set_mode(PaytableViewMode.STRATEGY)
        renderer.render()  # Should not raise
    
    def test_different_paytables(self, pygame_display, deuces_paytable):
        """Test paytable renderer works with different paytables"""
        renderer = PaytableRenderer(pygame_display, deuces_paytable)
        assert renderer.paytable is deuces_paytable
        renderer.render()  # Should work with any paytable


class TestPaytableViewer:
    """Tests for PaytableViewer"""
    
    def test_viewer_initialization(self, pygame_display, jacks_paytable):
        """Test paytable viewer initializes correctly"""
        viewer = PaytableViewer(pygame_display, jacks_paytable)
        assert not viewer.visible
    
    def test_show_paytable(self, pygame_display, jacks_paytable):
        """Test showing paytable"""
        viewer = PaytableViewer(pygame_display, jacks_paytable)
        viewer.show()
        assert viewer.visible
    
    def test_hide_paytable(self, pygame_display, jacks_paytable):
        """Test hiding paytable"""
        viewer = PaytableViewer(pygame_display, jacks_paytable)
        viewer.show()
        viewer.hide()
        assert not viewer.visible
    
    def test_toggle_paytable(self, pygame_display, jacks_paytable):
        """Test toggling paytable visibility"""
        viewer = PaytableViewer(pygame_display, jacks_paytable)
        assert not viewer.visible
        viewer.toggle()
        assert viewer.visible
        viewer.toggle()
        assert not viewer.visible
    
    def test_handle_right_key(self, pygame_display, jacks_paytable):
        """Test right arrow key switches to next mode"""
        viewer = PaytableViewer(pygame_display, jacks_paytable)
        initial_mode = viewer.renderer.mode
        viewer.handle_input(pygame.K_RIGHT)
        # Should switch to next mode
        modes = list(PaytableViewMode)
        current_idx = modes.index(initial_mode)
        expected_idx = (current_idx + 1) % len(modes)
        assert viewer.renderer.mode == modes[expected_idx]
    
    def test_handle_left_key(self, pygame_display, jacks_paytable):
        """Test left arrow key switches to previous mode"""
        viewer = PaytableViewer(pygame_display, jacks_paytable)
        viewer.renderer.set_mode(PaytableViewMode.DETAILED)
        viewer.handle_input(pygame.K_LEFT)
        assert viewer.renderer.mode == PaytableViewMode.SUMMARY
    
    def test_handle_d_key_closes_viewer(self, pygame_display, jacks_paytable):
        """Test D key closes the viewer"""
        viewer = PaytableViewer(pygame_display, jacks_paytable)
        viewer.show()
        viewer.handle_input(pygame.K_d)
        assert not viewer.visible
    
    def test_render_when_visible(self, pygame_display, jacks_paytable):
        """Test render method renders when visible"""
        viewer = PaytableViewer(pygame_display, jacks_paytable)
        viewer.show()
        viewer.render()  # Should not raise


class TestTutorialRenderer:
    """Tests for TutorialRenderer"""
    
    def test_renderer_initialization(self, pygame_display):
        """Test tutorial renderer initializes correctly"""
        renderer = TutorialRenderer(pygame_display)
        assert renderer.current_page == TutorialPage.WELCOME
    
    def test_next_page(self, pygame_display):
        """Test moving to next page"""
        renderer = TutorialRenderer(pygame_display)
        assert renderer.current_page == TutorialPage.WELCOME
        renderer.next_page()
        assert renderer.current_page == TutorialPage.OBJECTIVE
    
    def test_next_page_at_end(self, pygame_display):
        """Test next page at end does nothing"""
        renderer = TutorialRenderer(pygame_display)
        pages = list(TutorialPage)
        # Jump to last page
        renderer.current_page = pages[-1]
        last_page = pages[-1]
        renderer.next_page()
        assert renderer.current_page == last_page  # Should not advance
    
    def test_prev_page(self, pygame_display):
        """Test moving to previous page"""
        renderer = TutorialRenderer(pygame_display)
        renderer.next_page()
        assert renderer.current_page == TutorialPage.OBJECTIVE
        renderer.prev_page()
        assert renderer.current_page == TutorialPage.WELCOME
    
    def test_prev_page_at_beginning(self, pygame_display):
        """Test prev page at beginning does nothing"""
        renderer = TutorialRenderer(pygame_display)
        assert renderer.current_page == TutorialPage.WELCOME
        renderer.prev_page()
        assert renderer.current_page == TutorialPage.WELCOME  # Should not go back
    
    def test_page_content_exists(self, pygame_display):
        """Test all pages have content"""
        renderer = TutorialRenderer(pygame_display)
        for page in TutorialPage:
            assert page in renderer.pages
            assert 'title' in renderer.pages[page]
            assert 'content' in renderer.pages[page]
            assert 'tip' in renderer.pages[page]
    
    def test_render_welcome_page(self, pygame_display):
        """Test rendering welcome page does not crash"""
        renderer = TutorialRenderer(pygame_display)
        renderer.render()  # Should not raise
    
    def test_render_all_pages(self, pygame_display):
        """Test rendering all tutorial pages"""
        renderer = TutorialRenderer(pygame_display)
        for page in TutorialPage:
            renderer.current_page = page
            renderer.render()  # Should not raise


class TestTutorial:
    """Tests for Tutorial"""
    
    def test_tutorial_initialization(self, pygame_display):
        """Test tutorial initializes correctly"""
        tutorial = Tutorial(pygame_display)
        assert not tutorial.visible
    
    def test_show_tutorial(self, pygame_display):
        """Test showing tutorial"""
        tutorial = Tutorial(pygame_display)
        tutorial.show()
        assert tutorial.visible
        assert tutorial.renderer.current_page == TutorialPage.WELCOME
    
    def test_hide_tutorial(self, pygame_display):
        """Test hiding tutorial"""
        tutorial = Tutorial(pygame_display)
        tutorial.show()
        tutorial.hide()
        assert not tutorial.visible
    
    def test_toggle_tutorial(self, pygame_display):
        """Test toggling tutorial visibility"""
        tutorial = Tutorial(pygame_display)
        assert not tutorial.visible
        tutorial.toggle()
        assert tutorial.visible
        tutorial.toggle()
        assert not tutorial.visible
    
    def test_handle_right_key(self, pygame_display):
        """Test right arrow key goes to next page"""
        tutorial = Tutorial(pygame_display)
        tutorial.show()
        tutorial.handle_input(pygame.K_RIGHT)
        assert tutorial.renderer.current_page == TutorialPage.OBJECTIVE
    
    def test_handle_left_key(self, pygame_display):
        """Test left arrow key goes to previous page"""
        tutorial = Tutorial(pygame_display)
        tutorial.show()
        tutorial.renderer.next_page()
        tutorial.handle_input(pygame.K_LEFT)
        assert tutorial.renderer.current_page == TutorialPage.WELCOME
    
    def test_handle_d_key_closes_tutorial(self, pygame_display):
        """Test D key closes the tutorial"""
        tutorial = Tutorial(pygame_display)
        tutorial.show()
        tutorial.handle_input(pygame.K_d)
        assert not tutorial.visible
    
    def test_render_when_visible(self, pygame_display):
        """Test render method renders when visible"""
        tutorial = Tutorial(pygame_display)
        tutorial.show()
        tutorial.render()  # Should not raise
    
    def test_render_when_hidden(self, pygame_display):
        """Test render method does nothing when hidden"""
        tutorial = Tutorial(pygame_display)
        tutorial.render()  # Should not raise (does nothing)
        assert not tutorial.visible


class TestPaytableViewerIntegration:
    """Integration tests for paytable viewer with different paytables"""
    
    def test_paytable_viewer_with_jacks(self, pygame_display, jacks_paytable):
        """Test paytable viewer with Jacks or Better"""
        viewer = PaytableViewer(pygame_display, jacks_paytable)
        viewer.show()
        viewer.renderer.set_mode(PaytableViewMode.SUMMARY)
        viewer.render()
        assert viewer.visible
    
    def test_paytable_viewer_with_deuces(self, pygame_display, deuces_paytable):
        """Test paytable viewer with Deuces Wild"""
        viewer = PaytableViewer(pygame_display, deuces_paytable)
        viewer.show()
        viewer.renderer.set_mode(PaytableViewMode.ODDS)
        viewer.render()
        assert viewer.visible
    
    def test_modal_navigation(self, pygame_display, jacks_paytable):
        """Test navigating through all modes"""
        viewer = PaytableViewer(pygame_display, jacks_paytable)
        viewer.show()
        
        modes = [PaytableViewMode.SUMMARY, PaytableViewMode.DETAILED, 
                PaytableViewMode.ODDS, PaytableViewMode.STRATEGY]
        
        for mode in modes:
            viewer.renderer.set_mode(mode)
            viewer.render()
            assert viewer.renderer.mode == mode


class TestTutorialIntegration:
    """Integration tests for tutorial system"""
    
    def test_complete_tutorial_walkthrough(self, pygame_display):
        """Test walking through entire tutorial"""
        tutorial = Tutorial(pygame_display)
        tutorial.show()
        
        pages = list(TutorialPage)
        for page in pages:
            assert tutorial.renderer.current_page == page
            tutorial.renderer.render()
            if page != pages[-1]:
                tutorial.renderer.next_page()
    
    def test_tutorial_backwards_navigation(self, pygame_display):
        """Test navigating tutorial backwards"""
        tutorial = Tutorial(pygame_display)
        tutorial.show()
        
        # Go forward 5 pages
        for _ in range(5):
            tutorial.renderer.next_page()
        
        # Go back 5 pages
        for _ in range(5):
            tutorial.renderer.prev_page()
        
        assert tutorial.renderer.current_page == TutorialPage.WELCOME
