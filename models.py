"""
Models and Services
Модели данных и сервисы приложения
"""

import json
import pickle
import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime
from typing import List, Optional, Dict, Any
from dataclasses import dataclass, asdict, field
from enum import Enum
from uuid import uuid4
import logging
from logging.handlers import RotatingFileHandler

# ==================== ЛОГИРОВАНИЕ ====================
class LoggerSetup:
    """Настройка логирования приложения."""
    
    @staticmethod
    def get_logger(name: str = "TodoManager") -> logging.Logger:
        """Получить логгер."""
        logger = logging.getLogger(name)
        if not logger.handlers:
            logger.setLevel(logging.INFO)
            
            # Директория для логов
            log_dir = Path("logs")
            log_dir.mkdir(exist_ok=True)
            
            # Обработчик файла
            fh = RotatingFileHandler(
                log_dir / "todo_manager.log",
                maxBytes=5*1024*1024,
                backupCount=5,
                encoding='utf-8'
            )
            fh.setLevel(logging.DEBUG)
            
            # Обработчик консоли
            ch = logging.StreamHandler()
            ch.setLevel(logging.INFO)
            
            # Форматер
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            fh.setFormatter(formatter)
            ch.setFormatter(formatter)
            
            logger.addHandler(fh)
            logger.addHandler(ch)
        
        return logger

logger = LoggerSetup.get_logger()

# ==================== ПЕРЕЧИСЛЕНИЯ ====================
class Priority(Enum):
    """Приоритеты задач."""
    LOW = (1, "#90EE90", "🟢 Низкий")
    NORMAL = (2, "#87CEEB", "🔵 Обычный")
    HIGH = (3, "#FFD700", "🟡 Высокий")
    URGENT = (4, "#FF6347", "🔴 Срочный")
    
    @property
    def level(self) -> int:
        return self.value[0]
    
    @property
    def color(self) -> str:
        return self.value[1]
    
    @property
    def display(self) -> str:
        return self.value[2]

class TaskStatus(Enum):
    """Статусы задач."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    
    @property
    def display(self) -> str:
        labels = {
            "pending": "⏳ Отложено",
            "in_progress": "⚙️ В процессе",
            "completed": "✅ Выполнено",
            "cancelled": "❌ Отменено"
        }
        return labels[self.value]

# ==================== МОДЕЛИ ДАННЫХ ====================
@dataclass
class Task:
    """Модель задачи."""
    title: str
    description: str = ""
    priority: Priority = Priority.NORMAL
    status: TaskStatus = TaskStatus.PENDING
    due_date: Optional[datetime] = None
    tags: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    task_id: str = field(default_factory=lambda: str(uuid4())[:8])
    
    def to_dict(self) -> dict:
        """Преобразовать в словарь."""
        data = asdict(self)
        data['priority'] = self.priority.name
        data['status'] = self.status.value
        data['created_at'] = self.created_at.isoformat()
        data['updated_at'] = self.updated_at.isoformat()
        data['due_date'] = self.due_date.isoformat() if self.due_date else None
        return data
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Task':
        """Создать из словаря."""
        if isinstance(data['priority'], str):
            data['priority'] = Priority[data['priority']]
        if isinstance(data['status'], str):
            data['status'] = TaskStatus(data['status'])
        if isinstance(data['created_at'], str):
            data['created_at'] = datetime.fromisoformat(data['created_at'])
        if isinstance(data['updated_at'], str):
            data['updated_at'] = datetime.fromisoformat(data['updated_at'])
        if data.get('due_date') and isinstance(data['due_date'], str):
            data['due_date'] = datetime.fromisoformat(data['due_date'])
        return cls(**data)
    
    def mark_completed(self) -> None:
        """Отметить выполненной."""
        self.status = TaskStatus.COMPLETED
        self.updated_at = datetime.now()
    
    def mark_in_progress(self) -> None:
        """Отметить в процессе."""
        self.status = TaskStatus.IN_PROGRESS
        self.updated_at = datetime.now()
    
    def add_tag(self, tag: str) -> None:
        """Добавить метку."""
        if tag and tag not in self.tags:
            self.tags.append(tag)

# ==================== ХРАНИЛИЩЕ ====================
class Storage:
    """Базовый класс хранилища."""
    
    def __init__(self, file_path: str = "data/tasks.json"):
        self.file_path = Path(file_path)
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        self.tasks: List[Task] = []
    
    def load(self) -> List[Task]:
        """Загрузить задачи."""
        try:
            if self.file_path.suffix == '.json':
                return self._load_json()
            elif self.file_path.suffix == '.xml':
                return self._load_xml()
            elif self.file_path.suffix == '.bin':
                return self._load_binary()
        except Exception as e:
            logger.error(f"Failed to load tasks: {e}")
        return []
    
    def save(self, tasks: List[Task]) -> bool:
        """Сохранить задачи."""
        try:
            self.tasks = tasks
            if self.file_path.suffix == '.json':
                return self._save_json()
            elif self.file_path.suffix == '.xml':
                return self._save_xml()
            elif self.file_path.suffix == '.bin':
                return self._save_binary()
        except Exception as e:
            logger.error(f"Failed to save tasks: {e}")
            return False
        return True
    
    def _load_json(self) -> List[Task]:
        """Загрузить JSON."""
        if not self.file_path.exists():
            return []
        with open(self.file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        self.tasks = [Task.from_dict(t) for t in data]
        return self.tasks
    
    def _save_json(self) -> bool:
        """Сохранить JSON."""
        with open(self.file_path, 'w', encoding='utf-8') as f:
            json.dump([t.to_dict() for t in self.tasks], f, ensure_ascii=False, indent=2)
        return True
    
    def _load_xml(self) -> List[Task]:
        """Загрузить XML."""
        if not self.file_path.exists():
            return []
        tree = ET.parse(self.file_path)
        root = tree.getroot()
        self.tasks = []
        for task_elem in root.findall('task'):
            try:
                task_dict = {
                    'task_id': task_elem.get('id'),
                    'title': task_elem.findtext('title', ''),
                    'description': task_elem.findtext('description', ''),
                    'priority': task_elem.findtext('priority', 'NORMAL'),
                    'status': task_elem.findtext('status', 'pending'),
                    'created_at': task_elem.findtext('created_at'),
                    'updated_at': task_elem.findtext('updated_at'),
                    'due_date': task_elem.findtext('due_date'),
                    'tags': [t.text for t in task_elem.findall('.//tag')]
                }
                self.tasks.append(Task.from_dict(task_dict))
            except Exception as e:
                logger.warning(f"Failed to parse task: {e}")
        return self.tasks
    
    def _save_xml(self) -> bool:
        """Сохранить XML."""
        root = ET.Element('tasks')
        for task in self.tasks:
            task_elem = ET.SubElement(root, 'task', id=task.task_id)
            ET.SubElement(task_elem, 'title').text = task.title
            ET.SubElement(task_elem, 'description').text = task.description
            ET.SubElement(task_elem, 'priority').text = task.priority.name
            ET.SubElement(task_elem, 'status').text = task.status.value
            ET.SubElement(task_elem, 'created_at').text = task.created_at.isoformat()
            ET.SubElement(task_elem, 'updated_at').text = task.updated_at.isoformat()
            if task.due_date:
                ET.SubElement(task_elem, 'due_date').text = task.due_date.isoformat()
            tags_elem = ET.SubElement(task_elem, 'tags')
            for tag in task.tags:
                ET.SubElement(tags_elem, 'tag').text = tag
        tree = ET.ElementTree(root)
        tree.write(self.file_path, encoding='utf-8', xml_declaration=True)
        return True
    
    def _load_binary(self) -> List[Task]:
        """Загрузить Binary."""
        if not self.file_path.exists():
            return []
        with open(self.file_path, 'rb') as f:
            self.tasks = pickle.load(f)
        return self.tasks
    
    def _save_binary(self) -> bool:
        """Сохранить Binary."""
        with open(self.file_path, 'wb') as f:
            pickle.dump(self.tasks, f)
        return True

# ==================== СЕРВИС ЗАДАЧ ====================
class TaskService:
    """Сервис управления задачами."""
    
    def __init__(self, storage_format: str = "json"):
        """Инициализировать сервис."""
        file_ext = {'json': '.json', 'xml': '.xml', 'binary': '.bin'}[storage_format]
        self.storage = Storage(f"data/tasks{file_ext}")
        self.tasks = self.storage.load()
        self._observers = []
        logger.info(f"TaskService initialized with {storage_format} storage")
    
    def add_observer(self, callback) -> None:
        """Добавить наблюдателя."""
        if callback not in self._observers:
            self._observers.append(callback)
    
    def _notify_observers(self, event: str, data: dict = None) -> None:
        """Уведомить наблюдателей."""
        for callback in self._observers:
            try:
                callback(event, data or {})
            except Exception as e:
                logger.error(f"Observer notification failed: {e}")
    
    def create_task(self, title: str, description: str = "", priority: Priority = Priority.NORMAL,
                   due_date: Optional[datetime] = None) -> Task:
        """Создать задачу."""
        if not title or len(title) > 200:
            raise ValueError("Invalid title")
        
        task = Task(title=title.strip(), description=description, priority=priority, due_date=due_date)
        self.tasks.append(task)
        self.storage.save(self.tasks)
        self._notify_observers('task_created', {'task': task})
        logger.info(f"Task created: {task.task_id}")
        return task
    
    def update_task(self, task_id: str, **kwargs) -> Optional[Task]:
        """Обновить задачу."""
        task = self.get_task(task_id)
        if not task:
            return None
        
        for key, value in kwargs.items():
            if hasattr(task, key) and value is not None:
                setattr(task, key, value)
        
        task.updated_at = datetime.now()
        self.storage.save(self.tasks)
        self._notify_observers('task_updated', {'task': task})
        logger.info(f"Task updated: {task_id}")
        return task
    
    def delete_task(self, task_id: str) -> bool:
        """Удалить задачу."""
        task = next((t for t in self.tasks if t.task_id == task_id), None)
        if task:
            self.tasks.remove(task)
            self.storage.save(self.tasks)
            self._notify_observers('task_deleted', {'task_id': task_id})
            logger.info(f"Task deleted: {task_id}")
            return True
        return False
    
    def get_task(self, task_id: str) -> Optional[Task]:
        """Получить задачу."""
        return next((t for t in self.tasks if t.task_id == task_id), None)
    
    def get_all_tasks(self) -> List[Task]:
        """Получить все задачи."""
        return sorted(self.tasks, key=lambda t: (-t.priority.level, t.created_at))
    
    def get_tasks_by_status(self, status: TaskStatus) -> List[Task]:
        """Получить задачи по статусу."""
        return [t for t in self.tasks if t.status == status]
    
    def search_tasks(self, query: str) -> List[Task]:
        """Поиск задач."""
        q = query.lower()
        return [t for t in self.tasks if q in t.title.lower() or q in t.description.lower()]
    
    def get_overdue_tasks(self) -> List[Task]:
        """Получить просроченные задачи."""
        now = datetime.now()
        return [t for t in self.tasks 
                if t.due_date and t.due_date < now and t.status != TaskStatus.COMPLETED]
    
    def get_statistics(self) -> Dict[str, Any]:
        """Получить статистику."""
        total = len(self.tasks)
        completed = sum(1 for t in self.tasks if t.status == TaskStatus.COMPLETED)
        overdue = len(self.get_overdue_tasks())
        
        return {
            'total': total,
            'completed': completed,
            'pending': sum(1 for t in self.tasks if t.status == TaskStatus.PENDING),
            'in_progress': sum(1 for t in self.tasks if t.status == TaskStatus.IN_PROGRESS),
            'overdue': overdue,
            'completion_rate': (completed / total * 100) if total > 0 else 0
        }

# ==================== ЛОКАЛИЗАЦИЯ ====================
TRANSLATIONS = {
    'en': {
        'app_title': 'Smart To-Do Manager',
        'new_task': '✨ New Task',
        'search': '🔍 Search',
        'filter': '📋 Filter',
        'all': 'All',
        'pending': 'Pending',
        'in_progress': 'In Progress',
        'completed': 'Completed',
        'overdue': 'Overdue',
        'statistics': '📊 Statistics',
        'about': 'About',
        'exit': 'Exit',
        'save': 'Save',
        'cancel': 'Cancel',
        'delete': 'Delete',
        'title': 'Title',
        'description': 'Description',
        'priority': 'Priority',
        'due_date': 'Due Date',
        'tags': 'Tags',
        'status': 'Status',
        'confirm_delete': 'Are you sure?',
        'task_created': '✅ Task created',
        'task_updated': '✏️ Task updated',
        'task_deleted': '🗑️ Task deleted',
        'task_completed': '🎉 Task completed',
    },
    'ru': {
        'app_title': 'Умный список задач',
        'new_task': '✨ Новая задача',
        'search': '🔍 Поиск',
        'filter': '📋 Фильтр',
        'all': 'Все',
        'pending': 'Отложено',
        'in_progress': 'В процессе',
        'completed': 'Выполнено',
        'overdue': 'Просрочено',
        'statistics': '📊 Статистика',
        'about': 'О программе',
        'exit': 'Выход',
        'save': 'Сохранить',
        'cancel': 'Отмена',
        'delete': 'Удалить',
        'title': 'Название',
        'description': 'Описание',
        'priority': 'Приоритет',
        'due_date': 'Срок',
        'tags': 'Метки',
        'status': 'Статус',
        'confirm_delete': 'Вы уверены?',
        'task_created': '✅ Задача создана',
        'task_updated': '✏️ Задача обновлена',
        'task_deleted': '🗑️ Задача удалена',
        'task_completed': '🎉 Задача выполнена',
    }
}

class LocalizationManager:
    """Менеджер локализации."""
    
    def __init__(self, language: str = 'en'):
        self.language = language
    
    def get(self, key: str) -> str:
        """Получить переведённую строку."""
        return TRANSLATIONS.get(self.language, {}).get(key, key)
    
    def set_language(self, language: str) -> None:
        """Изменить язык."""
        if language in TRANSLATIONS:
            self.language = language

i18n = LocalizationManager('en')