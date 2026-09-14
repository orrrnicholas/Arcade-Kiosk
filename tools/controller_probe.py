"""Display raw Pygame events from a USB arcade controller."""

from __future__ import annotations

import pygame


def main() -> int:
    """Open a small event monitor and print controller input until it is closed."""
    pygame.init()
    pygame.joystick.init()
    screen = pygame.display.set_mode((800, 480))
    pygame.display.set_caption("Arcade Controller Probe")
    font = pygame.font.Font(None, 32)
    clock = pygame.time.Clock()

    controllers = []
    for index in range(pygame.joystick.get_count()):
        controller = pygame.joystick.Joystick(index)
        controller.init()
        controllers.append(controller)
        print(
            f"Controller {index}: {controller.get_name()} | "
            f"buttons={controller.get_numbuttons()} axes={controller.get_numaxes()} "
            f"hats={controller.get_numhats()}"
        )

    if not controllers:
        print("No controller detected. Check the USB connection and run this tool again.")

    recent_events = ["Move the joystick and press every button.", "Close the window when finished."]
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
            ):
                running = False
                continue

            if event.type in {
                pygame.JOYAXISMOTION,
                pygame.JOYHATMOTION,
                pygame.JOYBUTTONDOWN,
                pygame.JOYBUTTONUP,
            }:
                message = pygame.event.event_name(event.type)
                if event.type == pygame.JOYAXISMOTION:
                    message += f" axis={event.axis} value={event.value:.2f}"
                elif event.type == pygame.JOYHATMOTION:
                    message += f" hat={event.hat} value={event.value}"
                else:
                    message += f" button={event.button}"
                print(message)
                recent_events.append(message)
                recent_events = recent_events[-11:]

        screen.fill((20, 24, 28))
        heading = font.render("Arcade Controller Probe", True, (245, 190, 45))
        screen.blit(heading, (24, 20))
        for row, message in enumerate(recent_events):
            text = font.render(message, True, (235, 235, 235))
            screen.blit(text, (24, 70 + row * 34))
        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())