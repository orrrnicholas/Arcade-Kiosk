"""
Sound manager for video poker game
Handles button clicks, wins, and background music
"""
import pygame
import os
from typing import Dict, Optional
import sys

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config


class SoundManager:
    """
    Manages all game sounds and music
    
    Features:
    - Button click sounds
    - Win celebration sounds
    - Background music (optional)
    - Volume control
    """
    
    def __init__(self, enabled: bool = True):
        """
        Initialize sound manager with Raspberry Pi optimized settings
        
        Args:
            enabled: Whether sound is enabled
        """
        self.enabled = enabled and config.SOUND_ENABLED
        
        if self.enabled:
            # Use config settings for optimal Raspberry Pi performance
            pygame.mixer.init(
                frequency=config.AUDIO_MIXER_FREQUENCY,
                size=-16,
                channels=config.AUDIO_MIXER_CHANNELS,
                buffer=config.AUDIO_MIXER_BUFFER
            )
            pygame.mixer.set_num_channels(config.AUDIO_MIXER_CHANNELS)
        
        # Sound effects dictionary
        self.sounds: Dict[str, Optional[pygame.mixer.Sound]] = {}
        self._slot_reel_channel: Optional[pygame.mixer.Channel] = None
        self._bonus_music_active = False
        
        # Load sounds
        self._load_sounds()
        
        # Set volumes
        if self.enabled:
            pygame.mixer.music.set_volume(config.MUSIC_VOLUME)
    
    def _load_sounds(self):
        """
        Load all sound effects
        
        TODO: Replace placeholder sounds with actual audio files
        - Create or obtain button click sound (short, crisp)
        - Create or obtain win sound (celebratory, 1-2 seconds)
        - Create or obtain big win sound (longer, more exciting)
        - Place files in assets/sounds/ directory
        - Recommended formats: WAV (best compatibility) or OGG (better compression)
        """
        if not self.enabled:
            return
        
        # Define sound files
        sound_files = {
            'button_click': 'assets/sounds/button_click.wav',
            'win_small': 'assets/sounds/win_small.wav',  # < 10x bet
            'win_medium': 'assets/sounds/win_medium.wav',  # 10-50x bet
            'win_big': 'assets/sounds/win_big.wav',  # 50-100x bet
            'win_huge': 'assets/sounds/win_huge.wav',  # 100x+ bet
            'win_royal': 'assets/sounds/win_royal.wav',  # Royal flush special
            'deal': 'assets/sounds/deal.wav',
            'card_flip': 'assets/sounds/card_flip.wav',
            'credit_tick': 'assets/sounds/credit_tick.wav',
            'hold': 'assets/sounds/hold.wav',  # Hold card sound
            'unhold': 'assets/sounds/unhold.wav',  # Unhold card sound
            'error': 'assets/sounds/error.wav',  # Invalid action beep
            'slot_reel': 'assets/sounds/slot_reel.wav',
            'slot_double_diamond': 'assets/sounds/slot_double_diamond.wav',
            'slot_bonus_bell': 'assets/sounds/slot_bonus_bell.wav',
            'pinball_launch': 'assets/sounds/pinball_launch.wav',
            'pinball_bounce': 'assets/sounds/pinball_bounce.wav',
        }
        
        # Load each sound file (with error handling)
        for sound_name, filepath in sound_files.items():
            try:
                if os.path.exists(filepath):
                    sound = pygame.mixer.Sound(filepath)
                    sound.set_volume(config.SFX_VOLUME)
                    self.sounds[sound_name] = sound
                else:
                    # Create placeholder sound programmatically
                    self.sounds[sound_name] = self._create_placeholder_sound(sound_name)
            except Exception as e:
                print(f"Warning: Could not load sound '{sound_name}': {e}")
                self.sounds[sound_name] = None
    
    def _create_placeholder_sound(self, sound_type: str) -> Optional[pygame.mixer.Sound]:
        """
        Create a simple placeholder sound using pygame
        
        This generates basic beep sounds as placeholders.
        Replace these with actual audio files for production.
        
        Args:
            sound_type: Type of sound to create
            
        Returns:
            pygame.mixer.Sound or None
        """
        try:
            # Create a simple sound buffer
            sample_rate = 22050
            
            if sound_type == 'button_click':
                # Short beep
                duration = 0.1
                frequency = 800
            elif sound_type == 'credit_tick':
                # Very short tick for credit count-up (casino-style)
                duration = 0.04
                frequency = 1000
            elif sound_type == 'slot_reel':
                # Longer low mechanical hum for spinning reels
                duration = 0.3
                frequency = 160
            elif sound_type == 'slot_double_diamond':
                # Brighter accent for special DOUBLE_DIAMOND hit
                duration = 0.22
                frequency = 1650
            elif sound_type == 'slot_bonus_bell':
                # Casino-style bell when bonus is revealed on reel 3
                duration = 0.45
                frequency = 1450
            elif sound_type == 'pinball_launch':
                # Plunger/launch impact for bonus shot start
                duration = 0.18
                frequency = 900
            elif sound_type == 'pinball_bounce':
                # Short metallic click for ball pocket bounces
                duration = 0.08
                frequency = 1300
            elif sound_type == 'hold':
                # Quick positive beep for holding card
                duration = 0.08
                frequency = 1200
            elif sound_type == 'unhold':
                # Quick neutral beep for unholding card
                duration = 0.08
                frequency = 900
            elif sound_type == 'error':
                # Error beep - lower, slightly longer
                duration = 0.15
                frequency = 400
            elif sound_type == 'win_small':
                # Small win chime
                duration = 0.3
                frequency = 1000
            elif sound_type in ['win_medium', 'win_big', 'win_huge']:
                # Progressive win sounds
                duration = 0.5
                frequency = 1200
            elif sound_type == 'win_royal':
                # Royal flush - longer celebration
                duration = 1.0
                frequency = 1400
            elif sound_type in ['deal', 'card_flip']:
                # Card sounds
                duration = 0.12
                frequency = 700
            else:
                duration = 0.15
                frequency = 600
            
            # Generate simple sine wave (basic beep)
            import numpy as np
            
            samples = int(sample_rate * duration)
            t = np.linspace(0, duration, samples, False)
            wave = np.sin(2 * np.pi * frequency * t)
            
            # Apply envelope (fade in/out)
            envelope = np.ones(samples)
            fade_samples = int(samples * 0.1)
            envelope[:fade_samples] = np.linspace(0, 1, fade_samples)
            envelope[-fade_samples:] = np.linspace(1, 0, fade_samples)
            wave = wave * envelope
            
            # Convert to 16-bit integer
            wave = (wave * 32767).astype(np.int16)
            
            # Create stereo sound
            stereo_wave = np.column_stack((wave, wave))
            
            # Create pygame sound
            sound = pygame.mixer.Sound(buffer=stereo_wave)
            sound.set_volume(config.SFX_VOLUME * 0.3)  # Quieter for generated sounds
            
            return sound
            
        except Exception as e:
            print(f"Could not create placeholder sound: {e}")
            return None
    
    def play_button_click(self):
        """Play button click sound"""
        self._play_sound('button_click')
    
    def play_credit_tick(self):
        """Play credit tick sound (for count-up animation)"""
        self._play_sound('credit_tick')
    
    def play_hold(self):
        """Play hold card sound"""
        self._play_sound('hold')
    
    def play_unhold(self):
        """Play unhold card sound"""
        self._play_sound('unhold')
    
    def play_error(self):
        """Play error/invalid action sound"""
        self._play_sound('error')
    
    def play_win(self, payout: int, bet: int, hand_name: str = ""):
        """
        Play appropriate win sound based on payout amount
        
        Args:
            payout: Win amount in credits
            bet: Bet amount (to calculate multiplier)
            hand_name: Name of winning hand (for special sounds)
        """
        if payout == 0:
            return
        
        # Calculate win multiplier
        multiplier = payout / max(1, bet) if bet > 0 else 0
        
        # Royal flush gets special sound
        if 'Royal' in hand_name and 'Flush' in hand_name:
            self._play_sound('win_royal')
        # Huge win (100x+ bet)
        elif multiplier >= 100:
            self._play_sound('win_huge')
        # Big win (50-100x bet)
        elif multiplier >= 50:
            self._play_sound('win_big')
        # Medium win (10-50x bet)
        elif multiplier >= 10:
            self._play_sound('win_medium')
        # Small win (< 10x bet)
        else:
            self._play_sound('win_small')
    
    def play_deal(self):
        """Play card dealing sound"""
        self._play_sound('deal')

    def start_slot_reel_spin(self):
        """Start/keep a looping mechanical reel spin sound."""
        if not self.enabled:
            return

        reel_sound = self.sounds.get('slot_reel')
        if reel_sound is None:
            return

        if self._slot_reel_channel and self._slot_reel_channel.get_busy():
            return

        try:
            self._slot_reel_channel = reel_sound.play(loops=-1)
        except Exception as e:
            print(f"Error starting slot reel loop: {e}")

    def stop_slot_reel_spin(self):
        """Stop looping mechanical reel spin sound if active."""
        if not self.enabled:
            return

        if self._slot_reel_channel:
            try:
                self._slot_reel_channel.stop()
            except Exception as e:
                print(f"Error stopping slot reel loop: {e}")
        self._slot_reel_channel = None

    def play_slot_double_diamond(self):
        """Play special sound when DOUBLE_DIAMOND appears on the payline."""
        self._play_sound('slot_double_diamond')

    def play_slot_bonus_bell(self):
        """Play casino-style bell when the bonus feature is revealed."""
        self._play_sound('slot_bonus_bell')

    def play_pinball_launch(self):
        """Play plunger launch SFX when a bonus shot starts."""
        self._play_sound('pinball_launch')

    def play_pinball_bounce(self):
        """Play short pinball bounce/click while ball travels pockets."""
        self._play_sound('pinball_bounce')

    def start_bonus_music(self):
        """Start bonus feature music loop."""
        if not self.enabled or self._bonus_music_active:
            return

        bonus_music = 'assets/sounds/slot_bonus_music.mp3'
        if os.path.exists(bonus_music):
            self.play_music(bonus_music, loop=True)
            self._bonus_music_active = True

    def stop_bonus_music(self):
        """Stop bonus feature music when bonus mode ends."""
        if not self.enabled or not self._bonus_music_active:
            return

        self.stop_music()
        self._bonus_music_active = False
    
    def play_card_flip(self):
        """Play card flip sound"""
        self._play_sound('card_flip')
    
    def start_attract_mode(self):
        """Start attract mode music (plays when idle)"""
        self.stop_slot_reel_spin()
        self._bonus_music_active = False
        attract_music = 'assets/sounds/attract_mode.mp3'
        if os.path.exists(attract_music):
            self.play_music(attract_music, loop=True)
    
    def stop_attract_mode(self):
        """Stop attract mode music"""
        self.stop_music()
        self._bonus_music_active = False
        self._play_sound('card_flip')
    
    def _play_sound(self, sound_name: str):
        """
        Play a sound effect
        
        Args:
            sound_name: Name of sound to play
        """
        if not self.enabled:
            return
        
        if sound_name in self.sounds:
            sound = self.sounds[sound_name]
            if sound is not None:
                try:
                    sound.play()
                except Exception as e:
                    print(f"Error playing sound '{sound_name}': {e}")
    
    def play_music(self, music_file: str, loop: bool = True):
        """
        Play background music
        
        Args:
            music_file: Path to music file
            loop: Whether to loop the music
        """
        if not self.enabled:
            return
        
        try:
            if os.path.exists(music_file):
                pygame.mixer.music.load(music_file)
                pygame.mixer.music.play(-1 if loop else 0)
        except Exception as e:
            print(f"Error playing music: {e}")
    
    def stop_music(self):
        """Stop background music"""
        if self.enabled:
            pygame.mixer.music.stop()
    
    def set_volume(self, volume: float):
        """
        Set sound effects volume
        
        Args:
            volume: Volume level (0.0 to 1.0)
        """
        if not self.enabled:
            return
        
        volume = max(0.0, min(1.0, volume))
        for sound in self.sounds.values():
            if sound:
                sound.set_volume(volume)
    
    def set_music_volume(self, volume: float):
        """
        Set music volume
        
        Args:
            volume: Volume level (0.0 to 1.0)
        """
        if self.enabled:
            volume = max(0.0, min(1.0, volume))
            pygame.mixer.music.set_volume(volume)
    
    def cleanup(self):
        """Clean up sound resources"""
        self.stop_slot_reel_spin()
        if self.enabled:
            pygame.mixer.quit()


# Create placeholder sound files if they don't exist
def create_placeholder_soundfiles():
    """
    Create placeholder sound files in assets/sounds/ directory
    
    This function should be called once to set up the directory structure.
    Replace these with actual sound files for production.
    """
    sounds_dir = "assets/sounds"
    os.makedirs(sounds_dir, exist_ok=True)
    
    # Create empty placeholder files with instructions
    readme_content = """
ARCADE KIOSK SOUND FILES
=======================

This directory should contain the following sound files:

1. button_click.wav - Short click sound for button presses (0.1-0.2 seconds)
2. win_small.wav - Light win sound (<10x bet)
3. win_medium.wav - Medium win sound (10-50x bet)
4. win_big.wav - Big win sound (50-100x bet)
5. win_huge.wav - Huge win sound (100x+ bet)
6. win_royal.wav - Royal flush celebratory sound
7. deal.wav - Deal/stop impact sound (0.2-0.5 seconds)
8. card_flip.wav - Card flip sound (0.1-0.2 seconds)
9. credit_tick.wav - Very short tick for credit count-up (0.03-0.05 seconds)
10. hold.wav - Hold card confirmation sound
11. unhold.wav - Unhold card confirmation sound
12. error.wav - Invalid action beep
13. slot_reel.wav - Mechanical reel loop for spinning slots
14. slot_double_diamond.wav - Accent sound when DOUBLE_DIAMOND appears
15. slot_bonus_bell.wav - Casino bell when PINBALL bonus is revealed
16. pinball_launch.wav - Plunger launch sound when bonus shot fires
17. pinball_bounce.wav - Short metallic pocket/bounce click in bonus
18. slot_bonus_music.mp3 - Looping music during pinball bonus mode
19. attract_mode.mp3 - Music while kiosk is idle in menu

RECOMMENDED SOURCES FOR SOUNDS:
- freesound.org (free sound effects, CC licensed)
- zapsplat.com (free sound effects for games)
- Create your own using Audacity (free audio editor)

FILE FORMAT:
- WAV format recommended (best compatibility)
- 22050 Hz sample rate
- 16-bit depth
- Mono or stereo
- Bonus and attract tracks can be MP3 or OGG

VOLUME:
- Keep peak levels around -6dB to -3dB
- Normalize all sounds to similar loudness
- Avoid clipping or distortion

CREDIT TICK SOUND:
- This is the most important sound for authentic casino feel
- Should be very short (30-50ms)
- Simple click or beep sound
- Will play rapidly during credit count-up
- Real machines often use a simple relay click or electronic beep

The game will work without these files (using placeholder sounds),
but real sound effects greatly enhance the experience!
"""
    
    readme_path = os.path.join(sounds_dir, "README.txt")
    with open(readme_path, 'w') as f:
        f.write(readme_content)
    
    print(f"Created {sounds_dir} directory with README.txt")
    print("Add your sound files to this directory for production use.")
