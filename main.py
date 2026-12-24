import random
import pygame

# for export to an exe file
import sys
import os


def enable_dpi_awareness():
    if sys.platform == "win32":
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except (AttributeError, OSError):
                pass


def get_dpi_scale():
    if sys.platform == "win32":
        import ctypes
        import ctypes.wintypes
        user32 = ctypes.windll.user32
        try:
            return user32.GetDpiForSystem() / 96.0
        except (AttributeError, OSError):
            try:
                gdi32 = ctypes.windll.gdi32
                user32.GetDC.argtypes = [ctypes.wintypes.HWND]
                user32.GetDC.restype = ctypes.wintypes.HDC
                user32.ReleaseDC.argtypes = [ctypes.wintypes.HWND, ctypes.wintypes.HDC]
                user32.ReleaseDC.restype = ctypes.c_int
                gdi32.GetDeviceCaps.argtypes = [ctypes.wintypes.HDC, ctypes.c_int]
                gdi32.GetDeviceCaps.restype = ctypes.c_int

                hdc = user32.GetDC(0)
                dpi = gdi32.GetDeviceCaps(hdc, 88)
                user32.ReleaseDC(0, hdc)
                return dpi / 96.0
            except (AttributeError, OSError):
                pass
    return 1.0


def get_resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


enable_dpi_awareness()
pygame.init()

icon = pygame.image.load(get_resource_path("icon.png"))
pygame.display.set_icon(icon)

BASE_WIDTH, BASE_HEIGHT = 1366, 768

dpi_scale = get_dpi_scale()
info = pygame.display.Info()
max_scale = min(info.current_w / BASE_WIDTH, (info.current_h * 0.9) / BASE_HEIGHT)
SCALE = min(dpi_scale, max_scale) if dpi_scale > 1.0 else 1.0


def s(value):
    return round(value * SCALE)


def scale_image(img):
    if SCALE == 1.0:
        return img
    new_size = (round(img.get_width() * SCALE), round(img.get_height() * SCALE))
    return pygame.transform.smoothscale(img, new_size)


width, height = s(BASE_WIDTH), s(BASE_HEIGHT)
window = pygame.display.set_mode((width, height))
pygame.display.set_caption("Blackjack")
clock = pygame.time.Clock()

white = (255, 255, 255)
green = (0, 128, 0)
violet = (204, 153, 255)

font = pygame.font.Font(get_resource_path('CreteRound.ttf'), s(30))
fontValue = pygame.font.Font(get_resource_path('CreteRound.ttf'), s(48))

suits = ["spades", "hearts", "clubs", "diamonds"]
values = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]

card_images = {}
for suit in suits:
    for value in values:
        img = pygame.image.load(
            get_resource_path(f"cards/{value}_{suit}.png")
        ).convert_alpha()
        card_images[f"{value}_{suit}"] = scale_image(img)

# card_back = pygame.image.load(get_resource_path("cards/card_back.png")) # deprecated
raw_table = pygame.image.load(get_resource_path("table.png")).convert()
table_pic = raw_table if SCALE == 1.0 else pygame.transform.smoothscale(raw_table, (width, height))

player_y = 410
dealer_y = 120


def draw_text(text, font, color, x, y):
    text_surface = font.render(text, True, color)
    text_rect = text_surface.get_rect(center=(s(x), s(y)))
    window.blit(text_surface, text_rect)


def draw_status(game_over=False, outcome=""):
    dealer_hand_value = calculate_hand_value(dealer_hand)
    draw_text(f"Dealer Hand Value: {dealer_hand_value}", font, white, 683, 60)
    draw_text(f"{dealer_hand_value}", fontValue, white, 200, 200)

    player_hand_value = calculate_hand_value(player_hand)
    draw_text(f"Your Hand Value: {player_hand_value}", font, white, 683, 350)
    draw_text(f"{player_hand_value}", fontValue, white, 200, 500)

    if game_over:
        draw_text(outcome, fontValue, violet, 1150, 350)
        draw_text("Press R to play again!", font, white, 683, 650)
    else:
        draw_text("Choose an action: [H]it or [S]tand", font, white, 683, 650)


def draw_cards(hand, y, count=None):
    if count is None:
        count = len(hand)
    for i in range(count):
        card = hand[i]
        value, suit = card.split('_')
        card_image = card_images[f"{value}_{suit}"]
        window.blit(card_image, (s(300 + 150 * i), s(y)))


def create_deck():
    deck = [f"{value}_{suit}" for suit in suits for value in values]
    random.shuffle(deck)
    return deck


def animate_card_deal(card_image, start_pos, end_pos, animating_hand):
    steps = 30
    dx = (end_pos[0] - start_pos[0]) / steps
    dy = (end_pos[1] - start_pos[1]) / steps
    x, y = start_pos

    for _ in range(steps):
        pygame.event.pump()
        window.blit(table_pic, (0, 0))
        if animating_hand == "player":
            draw_cards(player_hand, player_y, len(player_hand) - 1)
            draw_cards(dealer_hand, dealer_y)
        elif animating_hand == "dealer":
            draw_cards(player_hand, player_y)
            draw_cards(dealer_hand, dealer_y, len(dealer_hand) - 1)
        window.blit(card_image, (round(x), round(y)))
        draw_status()
        pygame.display.update()
        x += dx
        y += dy


def deal_initial_cards(deck, player_hand, dealer_hand):
    deal_card(deck, player_hand, player_y, "player")
    deal_card(deck, dealer_hand, dealer_y, "dealer")
    deal_card(deck, player_hand, player_y, "player")


def deal_card(deck, hand, y, animating_hand):
    card = deck.pop()
    hand.append(card)
    value, suit = card.split('_')
    card_image = card_images[f"{value}_{suit}"]
    x_offset = s(300 + 150 * (len(hand) - 1))
    animate_card_deal(card_image, (width // 2, 0), (x_offset, s(y)), animating_hand)


def calculate_hand_value(hand):
    total = 0
    ace_count = 0
    for card in hand:
        value = card.split('_')[0]
        if value in ["J", "Q", "K"]:
            total += 10
        elif value == "A":
            total += 11
            ace_count += 1
        else:
            total += int(value)
    while total > 21 and ace_count > 0:
        total -= 10
        ace_count -= 1
    return total


def game_loop():
    global player_hand, dealer_hand
    game_over = False
    quit_game = False
    outcome = ""

    deck = create_deck()
    player_hand = []
    dealer_hand = []

    deal_initial_cards(deck, player_hand, dealer_hand)

    while not quit_game:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                quit_game = True

            if event.type == pygame.KEYDOWN:
                if game_over and event.key == pygame.K_r:
                    deck = create_deck()
                    player_hand.clear()
                    dealer_hand.clear()
                    game_over = False
                    outcome = ""
                    deal_initial_cards(deck, player_hand, dealer_hand)

                if not game_over:
                    player_hand_value = calculate_hand_value(player_hand)

                    if player_hand_value == 21:
                        outcome = "Black Jack!"
                        game_over = True

                    if event.key == pygame.K_h:
                        deal_card(deck, player_hand, player_y, "player")
                        player_hand_value = calculate_hand_value(player_hand)
                        if player_hand_value > 21:
                            outcome = "Player Bust!"
                            game_over = True
                        elif player_hand_value == 21:
                            deal_card(deck, dealer_hand, dealer_y, "dealer")
                            dealer_hand_value = calculate_hand_value(dealer_hand)
                            if dealer_hand_value == player_hand_value:
                                outcome = "Push!"
                            else:
                                outcome = "You win!"
                            game_over = True

                    elif event.key == pygame.K_s:
                        while calculate_hand_value(dealer_hand) < 17:
                            deal_card(deck, dealer_hand, dealer_y, "dealer")
                        dealer_hand_value = calculate_hand_value(dealer_hand)
                        player_hand_value = calculate_hand_value(player_hand)

                        if dealer_hand_value > 21:
                            outcome = "Dealer Bust!"
                        elif dealer_hand_value > player_hand_value:
                            outcome = "Dealer wins!"
                        elif dealer_hand_value < player_hand_value:
                            outcome = "You win!"
                        else:
                            outcome = "Push!"
                        game_over = True

        window.blit(table_pic, (0, 0))

        # window.blit(card_back, (450, 120)) # deprecated
        draw_cards(dealer_hand, dealer_y)
        draw_cards(player_hand, player_y)
        draw_status(game_over, outcome)

        pygame.display.update()
        clock.tick(60)

    pygame.quit()


game_loop()