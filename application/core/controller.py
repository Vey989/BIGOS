"""Obsługa kontrolerów przez pygame-ce; działa z padami widzianymi przez SDL/Linux."""
class ControllerManager:
    def __init__(self):
        self.pygame = None
        self.joysticks = []
        self.last_error = ""

    def scan(self):
        try:
            import pygame
            self.pygame = pygame
            if not pygame.get_init():
                pygame.init()
            if not pygame.joystick.get_init():
                pygame.joystick.init()
            self.joysticks = []
            for index in range(pygame.joystick.get_count()):
                pad = pygame.joystick.Joystick(index)
                if not pad.get_init():
                    pad.init()
                self.joysticks.append(pad)
            self.last_error = ""
        except Exception as exc:
            self.joysticks = []
            self.last_error = str(exc)
        return self.joysticks

    def get_names(self):
        return [pad.get_name() for pad in self.joysticks]
