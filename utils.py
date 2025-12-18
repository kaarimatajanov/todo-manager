"""
Utilities and Validators
Утилиты и валидаторы
"""

import re
from datetime import datetime
from typing import Tuple, Optional

class Validator:
    """Валидатор данных."""
    
    EMAIL_PATTERN = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    TAG_PATTERN = re.compile(r'^[a-zA-Z0-9_-]+$')
    
    @staticmethod
    def validate_title(title: str) -> Tuple[bool, Optional[str]]:
        """Валидировать название."""
        if not title or not title.strip():
            return False, "Title cannot be empty"
        if len(title) > 200:
            return False, "Title too long (max 200 characters)"
        return True, None
    
    @staticmethod
    def validate_description(desc: str) -> Tuple[bool, Optional[str]]:
        """Валидировать описание."""
        if len(desc) > 2000:
            return False, "Description too long (max 2000 characters)"
        return True, None
    
    @staticmethod
    def validate_date(date_str: str) -> Tuple[bool, Optional[datetime]]:
        """Валидировать дату."""
        try:
            date_obj = datetime.strptime(date_str, "%Y-%m-%d")
            return True, date_obj
        except ValueError:
            return False, "Invalid date format (use YYYY-MM-DD)"
    
    @staticmethod
    def validate_tag(tag: str) -> Tuple[bool, Optional[str]]:
        """Валидировать метку."""
        if not tag:
            return False, "Tag cannot be empty"
        if not Validator.TAG_PATTERN.match(tag):
            return False, "Invalid tag format"
        return True, None

class TextProcessor:
    """Обработчик текста."""
    
    @staticmethod
    def normalize(text: str) -> str:
        """Нормализовать текст."""
        text = re.sub(r'\s+', ' ', text)
        return text.strip()
    
    @staticmethod
    def extract_tags(text: str) -> list:
        """Извлечь теги из текста."""
        return re.findall(r'#(\w+)', text)
    
    @staticmethod
    def search_text(text: str, pattern: str) -> bool:
        """Поиск по шаблону."""
        try:
            return bool(re.search(pattern, text, re.IGNORECASE))
        except re.error:
            return False

# ==================== ЦВЕТОВАЯ ПАЛИТРА ====================
class Colors:
    """Современная цветовая палитра."""
    
    # Основные цвета
    PRIMARY = "#2563EB"           # Синий
    SECONDARY = "#10B981"         # Зелёный
    ACCENT = "#F59E0B"            # Золотой
    DANGER = "#EF4444"            # Красный
    
    # Нейтральные
    BACKGROUND = "#0F172A"        # Тёмный фон
    SURFACE = "#1E293B"           # Поверхность
    SURFACE_LIGHT = "#334155"     # Светлая поверхность
    BORDER = "#475569"            # Границы
    
    # Текст
    TEXT_PRIMARY = "#F1F5F9"       # Основной текст
    TEXT_SECONDARY = "#94A3B8"    # Вторичный текст
    
    # Статусы
    SUCCESS = "#10B981"           # Успех
    WARNING = "#F59E0B"           # Предупреждение
    ERROR = "#EF4444"             # Ошибка
    INFO = "#3B82F6"              # Информация
    
    # Приоритеты
    LOW = "#10B981"               # Низкий
    NORMAL = "#3B82F6"            # Обычный
    HIGH = "#F59E0B"              # Высокий
    URGENT = "#EF4444"            # Срочный

class Fonts:
    """Шрифты приложения."""
    
    TITLE = ("Segoe UI", 28, "bold")
    HEADING = ("Segoe UI", 16, "bold")
    SUBHEADING = ("Segoe UI", 12, "bold")
    NORMAL = ("Segoe UI", 11)
    SMALL = ("Segoe UI", 10)
    MONO = ("Courier New", 10)

class Spacing:
    """Расстояния."""
    XS = 4
    SM = 8
    MD = 12
    LG = 16
    XL = 24
    XXL = 32

# ==================== ТЕНЫ ====================
class ThemeConfig:
    """Конфигурация темы."""
    
    @staticmethod
    def get_button_style(bg: str = Colors.PRIMARY, fg: str = Colors.TEXT_PRIMARY) -> dict:
        """Стиль кнопки."""
        return {
            'bg': bg,
            'fg': fg,
            'font': Fonts.NORMAL,
            'padx': Spacing.MD,
            'pady': Spacing.SM,
            'relief': 'flat',
            'cursor': 'hand2',
            'activebackground': bg,
            'activeforeground': fg,
            'bd': 0,
            'highlightthickness': 0
        }
    
    @staticmethod
    def get_entry_style() -> dict:
        """Стиль поля ввода."""
        return {
            'font': Fonts.NORMAL,
            'bg': Colors.SURFACE_LIGHT,
            'fg': Colors.TEXT_PRIMARY,
            'insertbackground': Colors.PRIMARY,
            'relief': 'flat',
            'bd': 0,
            'highlightthickness': 1,
            'highlightcolor': Colors.PRIMARY,
            'highlightbackground': Colors.BORDER
        }
    
    @staticmethod
    def get_frame_style() -> dict:
        """Стиль рамки."""
        return {
            'bg': Colors.BACKGROUND,
            'relief': 'flat',
            'bd': 0
        }
    
    @staticmethod
    def get_label_style(size: str = 'normal') -> dict:
        """Стиль метки."""
        fonts = {
            'title': Fonts.TITLE,
            'heading': Fonts.HEADING,
            'subheading': Fonts.SUBHEADING,
            'normal': Fonts.NORMAL,
            'small': Fonts.SMALL
        }
        return {
            'font': fonts[size],
            'bg': Colors.BACKGROUND,
            'fg': Colors.TEXT_PRIMARY
        }