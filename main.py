import pygame
import os
import sys
import math
from sqlalchemy.orm import sessionmaker
from database.models import Puzzle, PuzzleCategory, PuzzleLanguage, engine
import random
import speech_recognition as sr
import arabic_reshaper
from bidi.algorithm import get_display
import threading
import time
import pyttsx3

SCREEN_WIDTH, SCREEN_HEIGHT = 1000, 700
BG_COLOR = (20, 25, 35)
ACCENT_COLOR = (0, 200, 150) 
HOVER_COLOR = (255, 180, 0)   
TEXT_COLOR = (230, 230, 230)
CHARACTER_FOLDER = "assets/characters"
FONT_PATH = "assets/font.ttf"
NPC_FOLDER = "assets/npcs"
SOUNDS_DIR = os.path.join("assets", "sounds")
pygame.mixer.init()
game_over_sound = pygame.mixer.Sound(os.path.join(SOUNDS_DIR, "over.wav"))
npc_interaction_sound = pygame.mixer.Sound(os.path.join(SOUNDS_DIR, "npc.wav"))
PLAYER_SPEED = 5

class GameManager:
    def __init__(self):
        self.used_npcs = [] 
        self.used_puzzles = []  
        self.available_npcs = [] 
        self.available_puzzles = []  
        self.current_session_npcs = [] 
        
    def get_fresh_npc(self, npcs):
        if not npcs:
            return None
            
        if len(self.used_npcs) >= len(npcs):
            self.used_npcs = []
            
        available = [npc for npc in npcs if npc[1] not in self.used_npcs]
        
        if not available:
            available = npcs
            
        selected_npc = random.choice(available)
        self.used_npcs.append(selected_npc[1])  
        
        return selected_npc
        
    def get_fresh_puzzle(self, puzzles):
        if not puzzles:
            return None
            
        if len(self.used_puzzles) >= len(puzzles):
            return None
            
        available = [p for p in puzzles if p['id'] not in self.used_puzzles]
        
        if not available:
            available = puzzles
            
        selected_puzzle = random.choice(available)
        self.used_puzzles.append(selected_puzzle['id'])
        
        return selected_puzzle

game_manager = GameManager()


class TTSManager:
    def __init__(self):
        self.engine = None
        self.is_speaking = False
        self.init_engine()
    
    def init_engine(self):
        try:
            self.engine = pyttsx3.init()
            self.engine.setProperty('rate', 150)  
            self.engine.setProperty('volume', 0.8)  
        except Exception as e:
            print(f"Could not initialize TTS engine: {e}")
            self.engine = None
    
    def speak_text(self, text, language):
        if not self.engine:
            return
        
        def speak_in_thread():
            try:
                self.is_speaking = True
                clean_text = text.replace('\n', ' ').strip()
                voices = self.engine.getProperty('voices')
                
                if language == PuzzleLanguage.ENGLISH:
                    for voice in voices:
                        if 'english' in voice.name.lower() or 'en' in voice.id.lower():
                            self.engine.setProperty('voice', voice.id)
                            break
                    self.engine.say(clean_text)
                elif language == PuzzleLanguage.PERSIAN:
                    for voice in voices:
                        if 'persian' in voice.name.lower() or 'fa' in voice.id.lower():
                            self.engine.setProperty('voice', voice.id)
                            break
                                
                    self.engine.say(clean_text)

                self.engine.runAndWait()
                
            except Exception as e:
                print(f"TTS Error: {e}")
            finally:
                self.is_speaking = False
        
        tts_thread = threading.Thread(target=speak_in_thread)
        tts_thread.daemon = True
        tts_thread.start()
    
    def stop_speaking(self):
        if self.engine and self.is_speaking:
            try:
                self.engine.stop()
                self.is_speaking = False
            except:
                pass

tts_manager = TTSManager()

class Theme:
    def __init__(self, name, bg_colors, accent_color, text_color, particle_color=None):
        self.name = name
        self.bg_colors = bg_colors
        self.accent_color = accent_color
        self.text_color = text_color
        self.particle_color = particle_color or accent_color


THEMES = {
    "cyberpunk": Theme(
        name="Cyberpunk",
        bg_colors=[(10, 0, 20), (30, 0, 50), (50, 0, 80)],
        accent_color=(255, 0, 150),
        text_color=(0, 255, 255),
        particle_color=(255, 0, 255)
    ),
    "forest": Theme(
        name="Forest",
        bg_colors=[(5, 20, 5), (15, 40, 15), (25, 60, 25)],
        accent_color=(50, 255, 50),
        text_color=(200, 255, 200),
        particle_color=(100, 255, 100)
    ),
    "ocean": Theme(
        name="Ocean",
        bg_colors=[(0, 10, 30), (0, 30, 60), (0, 50, 90)],
        accent_color=(0, 200, 255),
        text_color=(200, 240, 255),
        particle_color=(100, 200, 255)
    ),
    "desert": Theme(
        name="Desert",
        bg_colors=[(40, 25, 10), (60, 40, 20), (80, 55, 30)],
        accent_color=(255, 200, 100),
        text_color=(255, 240, 200),
        particle_color=(255, 150, 50)
    ),
    "space": Theme(
        name="Space",
        bg_colors=[(5, 5, 15), (10, 10, 25), (15, 15, 35)],
        accent_color=(200, 100, 255),
        text_color=(220, 220, 255),
        particle_color=(255, 255, 255)
    ),
    "fire": Theme(
        name="Fire",
        bg_colors=[(20, 5, 0), (40, 15, 0), (60, 25, 5)],
        accent_color=(255, 100, 0),
        text_color=(255, 200, 100),
        particle_color=(255, 50, 0)
    ),
    "ice": Theme(
        name="Ice",
        bg_colors=[(10, 15, 25), (20, 30, 45), (30, 45, 65)],
        accent_color=(100, 200, 255),
        text_color=(200, 230, 255),
        particle_color=(150, 220, 255)
    ),
    "sunset": Theme(
        name="Sunset",
        bg_colors=[(30, 10, 20), (50, 20, 30), (70, 30, 40)],
        accent_color=(255, 150, 100),
        text_color=(255, 220, 200),
        particle_color=(255, 100, 150)
    )
}

def load_custom_font(size, bold=False):
    font_path = os.path.join(os.path.dirname(__file__), FONT_PATH)
    
    if os.path.exists(font_path):
        try:
            return pygame.font.Font(font_path, size)
        except:
            print(f"Could not load custom font from {font_path}, using default font")
            return pygame.font.SysFont("arial", size, bold=bold)
    else:
        print(f"Font file not found at {font_path}, using default font")
        return pygame.font.SysFont("arial", size, bold=bold)

def create_pixelated_image(image, size):
    small = pygame.transform.scale(image, (size[0]//3, size[1]//3))
    pixelated = pygame.transform.scale(small, size)
    return pixelated

def load_characters():
    characters = []
    folder = os.path.join(os.path.dirname(__file__), CHARACTER_FOLDER)
    
    if not os.path.exists(folder):
        return characters
    
    for filename in os.listdir(folder):
        if filename.lower().endswith(('.png', '.jpg', '.jpeg')):
            try:
                path = os.path.join(folder, filename)
                img = pygame.image.load(path).convert_alpha()
                characters.append((img, filename))
            except:
                pass
    
    return characters

def calculate_positions(num_items):
    item_size = 150
    spacing = 200
    
    cols = min(num_items, 4)
    rows = math.ceil(num_items / cols)
    
    total_width = cols * spacing - (spacing - item_size)
    total_height = rows * spacing - (spacing - item_size)
    
    start_x = (SCREEN_WIDTH - total_width) // 2
    start_y = (SCREEN_HEIGHT - total_height) // 2 + 30
    
    positions = []
    for i in range(num_items):
        row = i // cols
        col = i % cols
        x = start_x + col * spacing
        y = start_y + row * spacing
        positions.append((x, y))
    
    return positions

def draw_gradient_background(screen):
    for y in range(SCREEN_HEIGHT):
        factor = y / SCREEN_HEIGHT
        r = int(BG_COLOR[0] + factor * 10)
        g = int(BG_COLOR[1] + factor * 15)
        b = int(BG_COLOR[2] + factor * 20)
        pygame.draw.line(screen, (r, g, b), (0, y), (SCREEN_WIDTH, y))

def draw_title(screen, font):
    bounce = math.sin(pygame.time.get_ticks() * 0.003) * 3
    
    title_text = "character selection"
    title_surface = font.render(title_text, True, TEXT_COLOR)
    title_rect = title_surface.get_rect(center=(SCREEN_WIDTH // 2, 60 + bounce))
    
    shadow_surface = font.render(title_text, True, (0, 0, 0))
    screen.blit(shadow_surface, (title_rect.x + 3, title_rect.y + 3))
    screen.blit(title_surface, title_rect)

def draw_character_card(screen, image, name, x, y, size, is_hovered, font):
    if is_hovered:
        scale = 1.1
        color = HOVER_COLOR
        float_offset = math.sin(pygame.time.get_ticks() * 0.008) * 5
    else:
        scale = 1.0
        color = ACCENT_COLOR
        float_offset = 0
    
    scaled_size = int(size * scale)
    draw_x = x + (size - scaled_size) // 2
    draw_y = y + (size - scaled_size) // 2 + float_offset
    
    bg_rect = pygame.Rect(draw_x - 10, draw_y - 10, scaled_size + 20, scaled_size + 20)
    pygame.draw.rect(screen, (40, 50, 65), bg_rect, border_radius=15)
    
    border_rect = pygame.Rect(draw_x - 5, draw_y - 5, scaled_size + 10, scaled_size + 10)
    pygame.draw.rect(screen, color, border_rect, 3, border_radius=10)
    
    scaled_image = pygame.transform.scale(image, (scaled_size, scaled_size))
    screen.blit(scaled_image, (draw_x, draw_y))
    
    clean_name = name.replace('.png', '').replace('.jpg', '').replace('.jpeg', '')
    name_surface = font.render(clean_name, True, TEXT_COLOR)
    name_rect = name_surface.get_rect(center=(x + size//2, draw_y + scaled_size + 25))
    
    shadow_surface = font.render(clean_name, True, (0, 0, 0))
    screen.blit(shadow_surface, (name_rect.x + 2, name_rect.y + 2))
    screen.blit(name_surface, name_rect)
    
    return pygame.Rect(x, y, size, size)

def draw_language_title(screen, font):
    bounce = math.sin(pygame.time.get_ticks() * 0.003) * 3
    
    title_text = "select language"
    title_surface = font.render(title_text, True, TEXT_COLOR)
    title_rect = title_surface.get_rect(center=(SCREEN_WIDTH // 2, 60 + bounce))
    
    shadow_surface = font.render(title_text, True, (0, 0, 0))
    screen.blit(shadow_surface, (title_rect.x + 3, title_rect.y + 3))
    screen.blit(title_surface, title_rect)

def draw_language_card(screen, text, x, y, size, is_hovered, font):
    if is_hovered:
        scale = 1.1
        color = HOVER_COLOR
        float_offset = math.sin(pygame.time.get_ticks() * 0.008) * 5
    else:
        scale = 1.0
        color = ACCENT_COLOR
        float_offset = 0
    
    scaled_size = int(size * scale)
    draw_x = x + (size - scaled_size) // 2
    draw_y = y + (size - scaled_size) // 2 + float_offset
    
    bg_rect = pygame.Rect(draw_x - 10, draw_y - 10, scaled_size + 20, scaled_size + 20)
    pygame.draw.rect(screen, (40, 50, 65), bg_rect, border_radius=15)
    
    border_rect = pygame.Rect(draw_x - 5, draw_y - 5, scaled_size + 10, scaled_size + 10)
    pygame.draw.rect(screen, color, border_rect, 3, border_radius=10)
    
    text_surface = font.render(text, True, TEXT_COLOR)
    text_rect = text_surface.get_rect(center=(draw_x + scaled_size//2, draw_y + scaled_size//2))
    
    shadow_surface = font.render(text, True, (0, 0, 0))
    screen.blit(shadow_surface, (text_rect.x + 2, text_rect.y + 2))
    screen.blit(text_surface, text_rect)
    
    return pygame.Rect(x, y, size, size)

def load_puzzles_by_language(language):
    Session = sessionmaker(bind=engine)
    session = Session()
    
    try:
        puzzles = session.query(Puzzle).filter(Puzzle.language == language).all()
        puzzle_data = []
        
        for puzzle in puzzles:
            puzzle_data.append({
                'id': puzzle.id,
                'category': puzzle.category,
                'text': puzzle.text,
                'speech': puzzle.speech,
                'answer': puzzle.answer,
                'hint': puzzle.hint,
                'points': puzzle.points,
                'visual_data': puzzle.visual_data
            })
        
        return puzzle_data
    
    except Exception as e:
        print(f"Error loading puzzles: {e}")
        return []
    
    finally:
        session.close()

def character_selection():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Character Selection")
    clock = pygame.time.Clock()
    
    title_font = load_custom_font(48, bold=True)
    char_font = load_custom_font(24)
    
    characters = load_characters()
    if not characters:
        return None
    
    char_size = 150
    pixelated_characters = []
    for img, name in characters:
        scaled_img = pygame.transform.scale(img, (char_size, char_size))
        pixelated_characters.append((scaled_img, name))
    
    positions = calculate_positions(len(pixelated_characters))
    
    selected_character = None
    running = True
    
    while running:
        mouse_pos = pygame.mouse.get_pos()
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                pygame.quit()
                sys.exit()
            
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                    pygame.quit()
                    sys.exit()
            
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for i, (img, name) in enumerate(pixelated_characters):
                    x, y = positions[i]
                    rect = pygame.Rect(x, y, char_size, char_size)
                    if rect.collidepoint(mouse_pos):
                        selected_character = name
                        running = False
                        break
        
        draw_gradient_background(screen)
        draw_title(screen, title_font)
        
        for i, (img, name) in enumerate(pixelated_characters):
            x, y = positions[i]
            rect = pygame.Rect(x, y, char_size, char_size)
            is_hovered = rect.collidepoint(mouse_pos)
            
            draw_character_card(screen, img, name, x, y, char_size, is_hovered, char_font)
        
        pygame.display.flip()
        clock.tick(60)
    
    return selected_character

def language_selection():
    screen = pygame.display.get_surface()
    clock = pygame.time.Clock()
    
    title_font = load_custom_font(48, bold=True)
    lang_font = load_custom_font(32, bold=True)
    
    languages = [
        ("English", PuzzleLanguage.ENGLISH),
        ("Farsi", PuzzleLanguage.PERSIAN)
    ]
    
    lang_size = 200
    positions = calculate_positions(len(languages))
    
    selected_language = None
    running = True
    
    while running:
        mouse_pos = pygame.mouse.get_pos()
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                pygame.quit()
                sys.exit()
            
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                    pygame.quit()
                    sys.exit()
            
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for i, (lang_text, lang_enum) in enumerate(languages):
                    x, y = positions[i]
                    rect = pygame.Rect(x, y, lang_size, lang_size)
                    if rect.collidepoint(mouse_pos):
                        selected_language = lang_enum
                        running = False
                        break
        
        draw_gradient_background(screen)
        draw_language_title(screen, title_font)
        
        for i, (lang_text, lang_enum) in enumerate(languages):
            x, y = positions[i]
            rect = pygame.Rect(x, y, lang_size, lang_size)
            is_hovered = rect.collidepoint(mouse_pos)
            
            draw_language_card(screen, lang_text, x, y, lang_size, is_hovered, lang_font)
        
        pygame.display.flip()
        clock.tick(60)
    
    return selected_language

def load_npcs():
    npcs = []
    folder = os.path.join(os.path.dirname(__file__), NPC_FOLDER)
    
    if not os.path.exists(folder):
        print(f"NPC folder not found: {folder}")
        return npcs
    
    for filename in os.listdir(folder):
        if filename.lower().endswith(('.png', '.jpg', '.jpeg')):
            try:
                path = os.path.join(folder, filename)
                img = pygame.image.load(path).convert_alpha()
                npcs.append((img, filename))
            except Exception as e:
                print(f"Could not load NPC: {filename}, Error: {e}")
                pass
    
    return npcs

def get_random_position():
    margin = 100
    x = random.randint(margin, SCREEN_WIDTH - margin)
    y = random.randint(margin, SCREEN_HEIGHT - margin)
    return x, y


def get_random_theme():
    return random.choice(list(THEMES.values()))

def draw_themed_gradient_background(screen, theme):
    for y in range(SCREEN_HEIGHT):
        factor = y / SCREEN_HEIGHT
        
        if len(theme.bg_colors) >= 3:
            if factor < 0.5:
                local_factor = factor * 2
                r = int(theme.bg_colors[0][0] + local_factor * (theme.bg_colors[1][0] - theme.bg_colors[0][0]))
                g = int(theme.bg_colors[0][1] + local_factor * (theme.bg_colors[1][1] - theme.bg_colors[0][1]))
                b = int(theme.bg_colors[0][2] + local_factor * (theme.bg_colors[1][2] - theme.bg_colors[0][2]))
            else:
                local_factor = (factor - 0.5) * 2
                r = int(theme.bg_colors[1][0] + local_factor * (theme.bg_colors[2][0] - theme.bg_colors[1][0]))
                g = int(theme.bg_colors[1][1] + local_factor * (theme.bg_colors[2][1] - theme.bg_colors[1][1]))
                b = int(theme.bg_colors[1][2] + local_factor * (theme.bg_colors[2][2] - theme.bg_colors[1][2]))
        else:
            r = int(theme.bg_colors[0][0] + factor * 10)
            g = int(theme.bg_colors[0][1] + factor * 15)
            b = int(theme.bg_colors[0][2] + factor * 20)
        
        pygame.draw.line(screen, (r, g, b), (0, y), (SCREEN_WIDTH, y))


def draw_themed_ui_element(screen, text, x, y, font, theme, shadow=True):
    if shadow:
        shadow_surface = font.render(text, True, (0, 0, 0))
        screen.blit(shadow_surface, (x + 2, y + 2))
    
    text_surface = font.render(text, True, theme.text_color)
    screen.blit(text_surface, (x, y))
    return text_surface.get_rect(topleft=(x, y))

def draw_themed_npc_glow(screen, npc_x, npc_y, npc_size, theme):
    glow_radius = npc_size + 20 + math.sin(pygame.time.get_ticks() * 0.005) * 10
    
    for i in range(5):
        alpha = 50 - i * 10
        radius = int(glow_radius - i * 5)
        
        glow_surface = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        glow_color = (*theme.accent_color, alpha)
        pygame.draw.circle(glow_surface, glow_color, (radius, radius), radius)
        
        screen.blit(glow_surface, (npc_x + npc_size//2 - radius, npc_y + npc_size//2 - radius))

def listen_for_answer_async(lang, result_container):
    if lang == PuzzleLanguage.ENGLISH: 
        lang = "en-US"
    elif lang == PuzzleLanguage.PERSIAN:
        lang = "fa-IR"

    recognizer = sr.Recognizer()
    try:
        with sr.Microphone() as source:
            print("Listening for answer...")
            audio = recognizer.listen(source, phrase_time_limit=5, timeout=1)
        
        response = recognizer.recognize_google(audio, language=lang) 
        print(f"Heard: {response}")
        result_container['answer'] = response.lower().strip()
        result_container['status'] = 'completed'
    except sr.WaitTimeoutError:
        print("Listening timeout")
        result_container['status'] = 'timeout'
    except sr.UnknownValueError:
        print("Could not understand audio")
        result_container['answer'] = ""
        result_container['status'] = 'completed'
    except sr.RequestError as e:
        print(f"Could not request results; {e}")
        result_container['answer'] = ""
        result_container['status'] = 'error'


def npc_interaction_screen(selected_character, selected_language):
    npc_interaction_sound.play()

    screen = pygame.display.get_surface()
    clock = pygame.time.Clock()
    
    current_theme = get_random_theme()
    
    npcs = load_npcs()
    if not npcs:
        print("No NPCs found!")
        return
    
    selected_npc = game_manager.get_fresh_npc(npcs)
        
    random_npc_img, random_npc_name = selected_npc
    npc_size = 200
    npc_img = pygame.transform.scale(random_npc_img, (npc_size, npc_size))
    
    print(f"Selected NPC: {random_npc_name}")
    
    npc_x, npc_y = get_random_position()
    
    character_path = os.path.join(os.path.dirname(__file__), CHARACTER_FOLDER, selected_character)
    player_size = 60
    if os.path.exists(character_path):
        player_img = pygame.image.load(character_path).convert_alpha()
        player_img = pygame.transform.scale(player_img, (player_size, player_size))
    else:
        player_img = pygame.Surface((player_size, player_size))
        player_img.fill(current_theme.accent_color)
    
    player_x, player_y = random.randint(50, 150), random.randint(50, 150)
    
    info_font = load_custom_font(24)
    
    interaction_cooldown = 0
    
    running = True
    
    while running:
        keys = pygame.key.get_pressed()
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                show_end_screen(screen)
                return
            
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                    show_end_screen(screen)
                    return

        if interaction_cooldown > 0:
            interaction_cooldown -= 1
        
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            player_x = max(0, player_x - PLAYER_SPEED)
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            player_x = min(SCREEN_WIDTH - player_size, player_x + PLAYER_SPEED)
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            player_y = max(0, player_y - PLAYER_SPEED)
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            player_y = min(SCREEN_HEIGHT - player_size, player_y + PLAYER_SPEED)
        
        player_rect = pygame.Rect(player_x, player_y, player_size, player_size)
        npc_rect = pygame.Rect(npc_x, npc_y, npc_size, npc_size)
        
        if player_rect.colliderect(npc_rect) and interaction_cooldown == 0:
            print(f"Player reached NPC: {random_npc_name}")
            interaction_cooldown = 60 
            running = False
            puzzle_interaction_loop(screen, load_puzzles_by_language(selected_language), 
                                  current_theme, selected_language, random_npc_name,
                                  selected_character, selected_language)
        
        draw_themed_gradient_background(screen, current_theme)
        draw_themed_npc_glow(screen, npc_x, npc_y, npc_size, current_theme)
        screen.blit(npc_img, (npc_x, npc_y))
        screen.blit(player_img, (player_x, player_y))
        
        clean_npc_name = random_npc_name.replace('.png', '').replace('.jpg', '').replace('.jpeg', '')
        draw_themed_ui_element(screen, f"Find NPC: {clean_npc_name}", 10, 10, info_font, current_theme)
        draw_themed_ui_element(screen, "Use WASD or Arrow Keys to move", 10, SCREEN_HEIGHT - 60, info_font, current_theme)
        
        if 'global_score' in globals():
            draw_themed_ui_element(screen, f"Total Score: {global_score}", 10, 70, info_font, current_theme)
            draw_themed_ui_element(screen, f"Questions Solved: {global_answered}/{total}", 10, 100, info_font, current_theme)
        
        distance = math.sqrt((player_x - npc_x)**2 + (player_y - npc_y)**2)
        draw_themed_ui_element(screen, f"Distance: {int(distance)}", 10, 40, info_font, current_theme)
        draw_themed_ui_element(screen, f"Theme: {current_theme.name}", SCREEN_WIDTH - 200, 10, info_font, current_theme)
        
        pygame.display.flip()
        clock.tick(60)

def farsi_to_finglish(text):
    mapping = {
        'ا': 'a', 'ب': 'b', 'پ': 'p', 'ت': 't', 'ث': 's', 'ج': 'j',
        'چ': 'ch', 'ح': 'h', 'خ': 'kh', 'د': 'd', 'ذ': 'z', 'ر': 'r',
        'ز': 'z', 'ژ': 'zh', 'س': 's', 'ش': 'sh', 'ص': 's', 'ض': 'z',
        'ط': 't', 'ظ': 'z', 'ع': 'a', 'غ': 'gh', 'ف': 'f', 'ق': 'gh',
        'ک': 'k', 'گ': 'g', 'ل': 'l', 'م': 'm', 'ن': 'n', 'و': 'v',
        'ه': 'h', 'ی': 'y', ' ': ' '
    }

    result = ''
    for char in text:
        result += mapping.get(char, char)
    return result

def puzzle_interaction_loop(screen, puzzles, theme, lang, npc_name, selected_character, selected_language):
    clock = pygame.time.Clock()
    font = load_custom_font(25)
    title_font = load_custom_font(20, bold=True)

    npc_image_path = os.path.join(os.path.dirname(__file__), NPC_FOLDER, npc_name)
    npc_img = None
    npc_size = 200
    if os.path.exists(npc_image_path):
        npc_img = pygame.image.load(npc_image_path).convert_alpha()
        npc_img = pygame.transform.scale(npc_img, (npc_size, npc_size))

    char_path = os.path.join(os.path.dirname(__file__), CHARACTER_FOLDER, selected_character)
    char_size = 100
    char_img = pygame.image.load(char_path).convert_alpha()
    char_img = pygame.transform.scale(char_img, (char_size, char_size))

    global global_score, global_answered, total
    if 'global_score' not in globals():
        global_score = 0
        global_answered = 0
        total = 0
    
    current_puzzle = game_manager.get_fresh_puzzle(puzzles)
    if not current_puzzle:
        print("No available puzzles!")
        return
    # if selected_language == PuzzleLanguage.PERSIAN:
    #     if not current_puzzle['speech']:
    #         tts_manager.speak_text(farsi_to_finglish(current_puzzle['text']), selected_language)
    #     else:
    #         tts_manager.speak_text(current_puzzle['speech'], selected_language)
    # else:

    tts_manager.speak_text(current_puzzle['text'], selected_language)

    awaiting_answer = False
    question_answered = False
    npc_text = "Press SPACE to answer"
    
    listening_thread = None
    listening_result = {'answer': '', 'status': 'idle'}
    listening_start_time = 0

    running = True
    while running:
        screen.fill((0, 0, 0))
        draw_themed_gradient_background(screen, theme)

        screen.blit(char_img, (SCREEN_WIDTH - npc_size - 500, SCREEN_HEIGHT - char_size - 90))
        if npc_img:
            screen.blit(npc_img, (SCREEN_WIDTH - npc_size - 200, SCREEN_HEIGHT - npc_size - 50))
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                tts_manager.stop_speaking()
                show_end_screen(screen, theme)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE and not awaiting_answer and not question_answered:
                    npc_text = "Listening..."
                    awaiting_answer = True
                    listening_result = {'answer': '', 'status': 'listening'}
                    listening_start_time = time.time()
                    tts_manager.stop_speaking()
                    
                    listening_thread = threading.Thread(
                        target=listen_for_answer_async, 
                        args=(lang, listening_result)
                    )
                    listening_thread.daemon = True
                    listening_thread.start()
                    
                elif event.key == pygame.K_ESCAPE:
                    running = False
                    tts_manager.stop_speaking()
                    show_end_screen(screen, theme)
                    return

        if awaiting_answer and not question_answered:
            current_time = time.time()
            
            if listening_result['status'] in ['completed', 'error']:
                user_answer = listening_result['answer']
                correct_answer = current_puzzle['answer'].lower().strip()

                if user_answer in ["خروج", "exit", "quit", "bye"]:
                    running = False
                    tts_manager.stop_speaking()
                    show_end_screen(screen, theme)
                    return
                
                if user_answer == correct_answer:

                    if selected_language == PuzzleLanguage.ENGLISH:
                        tts_manager.speak_text("Correct! Well done!", selected_language)
                    else:
                        tts_manager.speak_text("doroste", PuzzleLanguage.ENGLISH)

                    global_score += current_puzzle['points']
                    global_answered += 1
                    total += 1
                    
                    success_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
                    success_surface.fill((0, 150, 0))
                    success_surface.set_alpha(100)
                    screen.blit(success_surface, (0, 0))
                    
                    success_text = font.render("Correct!", True, (255, 255, 255))
                    screen.blit(success_text, (SCREEN_WIDTH//2 - success_text.get_width()//2, SCREEN_HEIGHT//2))
                    pygame.display.flip()
                    pygame.time.delay(2000)
                    
                    running = False
                    npc_interaction_screen(selected_character, selected_language)
                    return
                    
                elif user_answer in ["i don't know", "نمی‌دونم", "نمیدونم"]:
                    if selected_language == PuzzleLanguage.ENGLISH:
                        tts_manager.speak_text("No problem! Better luck next time!", selected_language)
                    else:
                        tts_manager.speak_text("ok moshkeli nist", PuzzleLanguage.ENGLISH)
                    
                    global_score -= current_puzzle['points'] // 2  
                    total += 1
                    
                    fail_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
                    fail_surface.fill((255, 0, 0))
                    fail_surface.set_alpha(100)
                    screen.blit(fail_surface, (0, 0))
                    
                    fail_text = font.render("OK, No problem!!", True, (255, 255, 255))
                    screen.blit(fail_text, (SCREEN_WIDTH//2 - fail_text.get_width()//2, SCREEN_HEIGHT//2))
                    
                    next_text = font.render("...", True, (255, 255, 255))
                    screen.blit(next_text, (SCREEN_WIDTH//2 - next_text.get_width()//2, SCREEN_HEIGHT//2 + 40))
                    
                    pygame.display.flip()
                    pygame.time.delay(2500)
                    
                    running = False
                    npc_interaction_screen(selected_character, selected_language)
                    return
                    
                else:
                    if selected_language == PuzzleLanguage.ENGLISH:
                        tts_manager.speak_text("Try again!", selected_language)
                    else:
                        tts_manager.speak_text("dobaare talaash kon", PuzzleLanguage.ENGLISH)
                        
                    wrong_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
                    wrong_surface.fill((0, 0, 255))
                    wrong_surface.set_alpha(100)
                    screen.blit(wrong_surface, (0, 0))
                    
                    wrong_text = font.render(f"Try again...!", True, (255, 255, 255))
                    screen.blit(wrong_text, (SCREEN_WIDTH//2 - wrong_text.get_width()//2, SCREEN_HEIGHT//2))
                    pygame.display.flip()
                    pygame.time.delay(1500)
                    
                    awaiting_answer = False 
                    npc_text = "Press SPACE to answer"
            
            elif listening_result['status'] == 'timeout' or (current_time - listening_start_time > 10):
                awaiting_answer = False
                npc_text = "Press SPACE to answer"
                listening_result['status'] = 'idle'
            
            elif listening_result['status'] == 'listening':
                dots_count = int((current_time - listening_start_time) * 2) % 4
                npc_text = "Listening" + "." * dots_count

        clean_npc_name = npc_name.replace('.png', '').replace('.jpg', '').replace('.jpeg', '')
        draw_themed_ui_element(screen, f"Talking with: {clean_npc_name}", 50, 10, title_font, theme)
        
        if current_puzzle:
            text = current_puzzle['text']
            lines = text.split('\n')
            line_height = 40
            x = 50
            y = 100
            color = theme.text_color

            for i, line in enumerate(lines):
                if any('\u0600' <= c <= '\u06FF' for c in line):
                    reshaped_line = arabic_reshaper.reshape(line)
                    display_line = get_display(reshaped_line)
                else:
                    display_line = line

                rendered = font.render(display_line, True, color)
                screen.blit(rendered, (x, y + i * line_height))

        draw_themed_ui_element(screen, f"Total Points: {global_score}", 50, 50, font, theme)
        draw_themed_ui_element(screen, f"Total Solved: {global_answered}/{total}", 300, 50, font, theme)

        dialog_font = load_custom_font(15)
        dialog_surface = dialog_font.render(npc_text, True, theme.text_color)
        dialog_rect = dialog_surface.get_rect(midbottom=(SCREEN_WIDTH - npc_size//2 - 200, SCREEN_HEIGHT - npc_size - 60))
        screen.blit(dialog_surface, dialog_rect)

        pygame.display.flip()
        clock.tick(30)

def show_end_screen(screen, theme=None):
    game_over_sound.play()
    global global_score, global_answered, total
    
    clock = pygame.time.Clock()
    title_font = load_custom_font(48, bold=True)
    subtitle_font = load_custom_font(32)
    info_font = load_custom_font(24)
    
    if global_score > 0:
        result_text = "YOU WIN!"
        result_color = (0, 255, 0)  
        bg_overlay_color = (0, 50, 0)  
        message = "Great job! You did amazing!"
    else:
        result_text = "OOPS!"
        result_color = (255, 0, 0)  
        bg_overlay_color = (50, 0, 0) 
        message = "Better luck next time!"
    
    start_time = pygame.time.get_ticks()
    
    running = True
    while running:
        current_time = pygame.time.get_ticks()
        elapsed = current_time - start_time
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE or event.key == pygame.K_SPACE or event.key == pygame.K_RETURN:
                    running = False
                    pygame.quit()
                    sys.exit()
        
        screen.fill((0, 0, 0))
        
        fade_alpha = min(255, elapsed // 10)
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.fill(bg_overlay_color)
        overlay.set_alpha(fade_alpha // 3)
        screen.blit(overlay, (0, 0))
        
        if elapsed > 500:  
            bounce = math.sin((elapsed - 500) * 0.01) * 10
            scale_factor = 1 + math.sin((elapsed - 500) * 0.008) * 0.1
            
            result_surface = title_font.render(result_text, True, result_color)
            
            scaled_width = int(result_surface.get_width() * scale_factor)
            scaled_height = int(result_surface.get_height() * scale_factor)
            scaled_surface = pygame.transform.scale(result_surface, (scaled_width, scaled_height))
            
            result_rect = scaled_surface.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 100 + bounce))
            
            shadow_surface = title_font.render(result_text, True, (0, 0, 0))
            shadow_scaled = pygame.transform.scale(shadow_surface, (scaled_width, scaled_height))
            screen.blit(shadow_scaled, (result_rect.x + 5, result_rect.y + 5))
            
            screen.blit(scaled_surface, result_rect)
        
        if elapsed > 1000:
            stats_alpha = min(255, (elapsed - 1000) // 5)
            
            message_surface = subtitle_font.render(message, True, result_color)
            message_surface.set_alpha(stats_alpha)
            message_rect = message_surface.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
            screen.blit(message_surface, message_rect)
            
            stats_y = SCREEN_HEIGHT // 2 + 80
            
            score_text = f"Final Score: {global_score}"
            score_surface = info_font.render(score_text, True, (255, 255, 255))
            score_surface.set_alpha(stats_alpha)
            score_rect = score_surface.get_rect(center=(SCREEN_WIDTH // 2, stats_y))
            screen.blit(score_surface, score_rect)
            
            solved_text = f"Questions Solved: {global_answered}/{total}"
            solved_surface = info_font.render(solved_text, True, (255, 255, 255))
            solved_surface.set_alpha(stats_alpha)
            solved_rect = solved_surface.get_rect(center=(SCREEN_WIDTH // 2, stats_y + 40))
            screen.blit(solved_surface, solved_rect)
            
            if total > 0:
                percentage = (global_answered / total) * 100
                percentage_text = f"Success Rate: {percentage:.1f}%"
                percentage_surface = info_font.render(percentage_text, True, (255, 255, 255))
                percentage_surface.set_alpha(stats_alpha)
                percentage_rect = percentage_surface.get_rect(center=(SCREEN_WIDTH // 2, stats_y + 80))
                screen.blit(percentage_surface, percentage_rect)
        
        if elapsed > 2000:
            guide_alpha = min(255, (elapsed - 2000) // 10)
            guide_text = "Press ESC, SPACE or ENTER to exit"
            guide_surface = info_font.render(guide_text, True, (150, 150, 150))
            guide_surface.set_alpha(guide_alpha)
            guide_rect = guide_surface.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 50))
            screen.blit(guide_surface, guide_rect)
        
        if global_score > 0 and elapsed > 1500:
            for i in range(20):
                particle_time = (elapsed - 1500 + i * 100) * 0.01
                x = SCREEN_WIDTH // 2 + math.sin(particle_time) * (100 + i * 10)
                y = SCREEN_HEIGHT // 2 + math.cos(particle_time * 0.7) * (50 + i * 5)
                
                if 0 <= x <= SCREEN_WIDTH and 0 <= y <= SCREEN_HEIGHT:
                    particle_alpha = max(0, 255 - (elapsed - 1500) // 20)
                    if particle_alpha > 0:
                        particle_color = (*result_color, particle_alpha)
                        particle_surface = pygame.Surface((6, 6), pygame.SRCALPHA)
                        pygame.draw.circle(particle_surface, particle_color, (3, 3), 3)
                        screen.blit(particle_surface, (int(x), int(y)))
        
        pygame.display.flip()
        clock.tick(60)

def main():
    global global_score, global_answered,total
    total = 0
    global_score = 0
    global_answered = 0
    
    selected_character = character_selection()
    if not selected_character:
        print("No character selected")
        return
    
    print(f"Selected character: {selected_character}")
    
    selected_language = language_selection()
    if not selected_language:
        print("No language selected")
        return
    
    print(f"Selected language: {selected_language}")
    
    npc_interaction_screen(selected_character, selected_language)
    
    pygame.quit()

if __name__ == "__main__":
    main()
