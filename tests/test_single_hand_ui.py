#!/usr/bin/env python3
"""
Quick test of single hand UI rendering
"""
if __name__ != "__main__":
    import pytest

    pytest.skip("interactive UI script", allow_module_level=True)

import pygame
import sys

# Initialize pygame
pygame.init()
screen = pygame.display.set_mode((1280, 800), flags=pygame.DOUBLEBUF)
pygame.display.set_caption("Single Hand UI Test")
clock = pygame.time.Clock()

# Import game modules
from game.poker_game import VideoPokerGame, GameState
from display.arcade_renderer import ArcadeRenderer

# Create a single hand game
game = VideoPokerGame(variant="Jacks or Better", num_hands=1, denomination=0.25)
renderer = ArcadeRenderer(screen)

# Deal initial hand (bet 1 credit)
game.place_bet(1)
game.deal_initial()

# Main test loop
running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
            elif event.key == pygame.K_d:
                # Draw
                game.draw()
            elif event.key == pygame.K_1:
                # Hold card 1
                if game.hands[0]:
                    game.hands[0].held[0] = not game.hands[0].held[0]
            elif event.key == pygame.K_2:
                # Hold card 2
                if game.hands[0]:
                    game.hands[0].held[1] = not game.hands[0].held[1]
            elif event.key == pygame.K_3:
                # Hold card 3
                if game.hands[0]:
                    game.hands[0].held[2] = not game.hands[0].held[2]
            elif event.key == pygame.K_4:
                # Hold card 4
                if game.hands[0]:
                    game.hands[0].held[3] = not game.hands[0].held[3]
            elif event.key == pygame.K_5:
                # Hold card 5
                if game.hands[0]:
                    game.hands[0].held[4] = not game.hands[0].held[4]
            elif event.key == pygame.K_b:
                # Increase bet
                game.current_bet = min(5, game.current_bet + 1)
            elif event.key == pygame.K_m:
                # Max bet
                game.current_bet = 5
    
    # Render
    renderer.render(game)
    clock.tick(60)

pygame.quit()
sys.exit()
