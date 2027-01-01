"""Stands in for dialog.py, which asks questions in a window."""
import pygame

AGAIN = pygame.K_BACKSPACE, pygame.K_BACKQUOTE    # the last message again


def key_of(event):
    return event.key
