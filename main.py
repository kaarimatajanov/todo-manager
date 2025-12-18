"""
Smart To-Do Manager - Modern GUI Application
Умный список задач - Современное приложение с графическим интерфейсом
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, scrolledtext
from datetime import datetime, timedelta
from typing import Optional
import threading
from models import (
    Task, Priority, TaskStatus, TaskService, LocalizationManager,
    logger, TRANSLATIONS
)
from utils import Validator, TextProcessor, Colors, Fonts, Spacing, ThemeConfig

class NotificationManager:
    """Менеджер уведомлений."""
    
    def __init__(self, root: tk.Tk):
        self.root = root
        self.notification_window = None
    
    def show(self, title: str, message: str, bg: str = Colors.SUCCESS, duration: int = 3000) -> None:
        """Показать уведомление."""
        if self.notification_window:
            self.notification_window.destroy()
        
        self.notification_window = tk.Toplevel(self.root)
        self.notification_window.wm_overrideredirect(True)
        
        # Позиция уведомления
        x = self.root.winfo_x() + self.root.winfo_width() - 320
        y = self.root.winfo_y() + 20
        self.notification_window.geometry(f"+{x}+{y}")
        
        # Стиль уведомления
        frame = tk.Frame(self.notification_window, bg=bg, relief=tk.FLAT, bd=0)
        frame.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)
        
        # Содержимое
        content_frame = tk.Frame(frame, bg=bg, relief=tk.FLAT, bd=0)
        content_frame.pack(fill=tk.BOTH, expand=True, padx=Spacing.MD, pady=Spacing.MD)
        
        tk.Label(
            content_frame,
            text=title,
            font=Fonts.SUBHEADING,
            bg=bg,
            fg=Colors.BACKGROUND
        ).pack(anchor=tk.W)
        
        tk.Label(
            content_frame,
            text=message,
            font=Fonts.SMALL,
            bg=bg,
            fg=Colors.BACKGROUND,
            wraplength=300,
            justify=tk.LEFT
        ).pack(anchor=tk.W, pady=(Spacing.SM, 0))
        
        # Прогресс-бар
        progress = tk.Frame(frame, bg=Colors.BACKGROUND, height=3)
        progress.pack(fill=tk.X, side=tk.BOTTOM)
        
        # Анимация исчезновения
        def fade_out(step=0):
            if step < 20:
                self.root.after(duration // 20, lambda: fade_out(step + 1))
            else:
                try:
                    self.notification_window.destroy()
                except:
                    pass
        
        self.root.after(duration, fade_out)

class TaskDialog:
    """Диалоговое окно для создания/редактирования задачи."""
    
    def __init__(self, parent: tk.Tk, task: Optional[Task] = None, i18n: LocalizationManager = None):
        self.parent = parent
        self.task = task
        self.i18n = i18n if i18n else LocalizationManager('ru')
        self.result = None
        
        self.window = tk.Toplevel(parent)
        self.window.title(self.i18n.get('new_task') if not task else f"Редактировать: {task.title}")
        self.window.geometry("500x600")
        self.window.config(**ThemeConfig.get_frame_style())
        self.window.transient(parent)
        self.window.grab_set()
        
        self._create_widgets()
        if task:
            self._load_data()
    
    def _create_widgets(self) -> None:
        """Создать элементы диалога."""
        main_frame = tk.Frame(self.window, **ThemeConfig.get_frame_style())
        main_frame.pack(fill=tk.BOTH, expand=True, padx=Spacing.LG, pady=Spacing.LG)
        
        # Название
        tk.Label(main_frame, text=self.i18n.get('title'), **ThemeConfig.get_label_style('subheading')).pack(anchor=tk.W, pady=(0, Spacing.SM))
        self.title_entry = tk.Entry(main_frame, **ThemeConfig.get_entry_style())
        self.title_entry.pack(fill=tk.X, pady=(0, Spacing.MD))
        self.title_entry.focus()
        
        # Описание
        tk.Label(main_frame, text=self.i18n.get('description'), **ThemeConfig.get_label_style('subheading')).pack(anchor=tk.W, pady=(0, Spacing.SM))
        self.desc_text = scrolledtext.ScrolledText(
            main_frame,
            height=6,
            wrap=tk.WORD,
            **ThemeConfig.get_entry_style()
        )
        self.desc_text.pack(fill=tk.BOTH, expand=True, pady=(0, Spacing.MD))
        
        # Приоритет
        tk.Label(main_frame, text=self.i18n.get('priority'), **ThemeConfig.get_label_style('subheading')).pack(anchor=tk.W, pady=(0, Spacing.SM))
        self.priority_var = tk.StringVar(value=Priority.NORMAL.name)
        priority_frame = tk.Frame(main_frame, **ThemeConfig.get_frame_style())
        priority_frame.pack(fill=tk.X, pady=(0, Spacing.MD))
        
        for priority in Priority:
            rb = tk.Radiobutton(
                priority_frame,
                text=priority.display,
                variable=self.priority_var,
                value=priority.name,
                **ThemeConfig.get_label_style('normal'),
                selectcolor=priority.color,
                activebackground=Colors.SURFACE,
                activeforeground=Colors.TEXT_PRIMARY
            )
            rb.pack(anchor=tk.W, padx=(0, Spacing.MD))
        
        # Срок выполнения
        tk.Label(main_frame, text=self.i18n.get('due_date'), **ThemeConfig.get_label_style('subheading')).pack(anchor=tk.W, pady=(0, Spacing.SM))
        self.due_date_entry = tk.Entry(main_frame, **ThemeConfig.get_entry_style())
        self.due_date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.due_date_entry.pack(fill=tk.X, pady=(0, Spacing.MD))
        
        # Теги
        tk.Label(main_frame, text="Теги (через запятую)", **ThemeConfig.get_label_style('subheading')).pack(anchor=tk.W, pady=(0, Spacing.SM))
        self.tags_entry = tk.Entry(main_frame, **ThemeConfig.get_entry_style())
        self.tags_entry.pack(fill=tk.X, pady=(0, Spacing.MD))
        
        # Кнопки
        button_frame = tk.Frame(main_frame, **ThemeConfig.get_frame_style())
        button_frame.pack(fill=tk.X, pady=(Spacing.MD, 0))
        
        tk.Button(
            button_frame,
            text=self.i18n.get('save'),
            **ThemeConfig.get_button_style(Colors.PRIMARY, "#000000"),
            command=self._save
        ).pack(side=tk.RIGHT, padx=(Spacing.SM, 0))
        
        tk.Button(
            button_frame,
            text=self.i18n.get('cancel'),
            **ThemeConfig.get_button_style(Colors.SURFACE_LIGHT, "#000000"),
            command=self.window.destroy
        ).pack(side=tk.RIGHT)
    
    def _load_data(self) -> None:
        """Загрузить данные задачи."""
        self.title_entry.insert(0, self.task.title)
        self.desc_text.insert("1.0", self.task.description)
        self.priority_var.set(self.task.priority.name)
        if self.task.due_date:
            self.due_date_entry.delete(0, tk.END)
            self.due_date_entry.insert(0, self.task.due_date.strftime("%Y-%m-%d"))
        if self.task.tags:
            self.tags_entry.insert(0, ", ".join(self.task.tags))
    
    def _save(self) -> None:
        """Сохранить задачу."""
        title = self.title_entry.get().strip()
        valid, error = Validator.validate_title(title)
        if not valid:
            error_ru = "Название не может быть пустым" if "empty" in error.lower() else "Название слишком длинное (максимум 200 символов)"
            messagebox.showerror("Ошибка", error_ru)
            return
        
        description = self.desc_text.get("1.0", tk.END).strip()
        valid, error = Validator.validate_description(description)
        if not valid:
            error_ru = "Описание слишком длинное (максимум 2000 символов)"
            messagebox.showerror("Ошибка", error_ru)
            return
        
        due_date_str = self.due_date_entry.get().strip()
        due_date = None
        if due_date_str:
            valid, due_date = Validator.validate_date(due_date_str)
            if not valid:
                messagebox.showerror("Ошибка", "Неверный формат даты (используйте ГГГГ-ММ-ДД)")
                return
        
        # Обработка тегов
        tags_str = self.tags_entry.get().strip()
        tags = []
        if tags_str:
            tags = [tag.strip() for tag in tags_str.split(',') if tag.strip()]
        
        self.result = {
            'title': title,
            'description': description,
            'priority': Priority[self.priority_var.get()],
            'due_date': due_date,
            'tags': tags
        }
        self.window.destroy()

class TaskFrame(tk.Frame):
    """Виджет для отображения задачи."""
    
    def __init__(self, parent, task: Task, on_complete=None, on_edit=None, on_delete=None, on_duplicate=None, **kwargs):
        super().__init__(parent, **ThemeConfig.get_frame_style(), **kwargs)
        
        self.task = task
        self.on_complete = on_complete
        self.on_edit = on_edit
        self.on_delete = on_delete
        self.on_duplicate = on_duplicate
        
        self.config(bg=Colors.SURFACE, relief=tk.FLAT, bd=0)
        self.pack_propagate(False)
        
        self._create_widgets()
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
    
    def _create_widgets(self) -> None:
        """Создать элементы."""
        # Основной контейнер
        main = tk.Frame(self, bg=Colors.SURFACE, relief=tk.FLAT, bd=0)
        main.pack(fill=tk.BOTH, expand=True, padx=Spacing.MD, pady=Spacing.SM)
        
        # Чекбокс
        self.var = tk.BooleanVar(value=self.task.status == TaskStatus.COMPLETED)
        cb = tk.Checkbutton(
            main,
            variable=self.var,
            command=self.on_complete,
            bg=Colors.SURFACE,
            activebackground=Colors.SURFACE,
            fg=Colors.PRIMARY,
            activeforeground=Colors.PRIMARY,
            bd=0,
            highlightthickness=0,
            font=("Arial", 14)
        )
        cb.pack(side=tk.LEFT, padx=(0, Spacing.MD))
        
        # Информация о задаче
        info_frame = tk.Frame(main, bg=Colors.SURFACE, relief=tk.FLAT, bd=0)
        info_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Название
        title_color = Colors.TEXT_SECONDARY if self.task.status == TaskStatus.COMPLETED else Colors.TEXT_PRIMARY
        title_label = tk.Label(
            info_frame,
            text=self.task.title,
            font=Fonts.NORMAL,
            bg=Colors.SURFACE,
            fg=title_color,
            justify=tk.LEFT
        )
        title_label.pack(anchor=tk.W)
        
        # Мета-информация
        meta = f"{self.task.priority.display} • {self.task.status.display}"
        if self.task.due_date:
            meta += f" • 📅 {self.task.due_date.strftime('%Y-%m-%d')}"
        
        meta_label = tk.Label(
            info_frame,
            text=meta,
            font=Fonts.SMALL,
            bg=Colors.SURFACE,
            fg=Colors.TEXT_SECONDARY
        )
        meta_label.pack(anchor=tk.W)
        
        # Кнопки действий
        action_frame = tk.Frame(main, bg=Colors.SURFACE, relief=tk.FLAT, bd=0)
        action_frame.pack(side=tk.RIGHT, padx=(Spacing.MD, 0))
        
        # Теги
        if self.task.tags:
            tags_text = " ".join([f"#{tag}" for tag in self.task.tags])
            tags_label = tk.Label(
                info_frame,
                text=tags_text,
                font=Fonts.SMALL,
                bg=Colors.SURFACE,
                fg=Colors.ACCENT
            )
            tags_label.pack(anchor=tk.W, pady=(Spacing.XS, 0))
        
        if self.on_edit:
            btn_style = ThemeConfig.get_button_style(Colors.ACCENT, "#000000")
            btn_style['font'] = Fonts.HEADING
            tk.Button(
                action_frame,
                text="✎",
                width=2,
                height=1,
                **btn_style,
                command=self.on_edit
            ).pack(side=tk.LEFT, padx=(0, Spacing.SM))
        
        if self.on_duplicate:
            btn_style = ThemeConfig.get_button_style(Colors.INFO, "#000000")
            btn_style['font'] = Fonts.HEADING
            tk.Button(
                action_frame,
                text="📋",
                width=2,
                height=1,
                **btn_style,
                command=self.on_duplicate
            ).pack(side=tk.LEFT, padx=(0, Spacing.SM))
        
        if self.on_delete:
            btn_style = ThemeConfig.get_button_style(Colors.DANGER, "#000000")
            btn_style['font'] = Fonts.HEADING
            tk.Button(
                action_frame,
                text="✕",
                width=2,
                height=1,
                **btn_style,
                command=self.on_delete
            ).pack(side=tk.LEFT)
    
    def _on_enter(self, event) -> None:
        """При входе мыши."""
        self.config(bg=Colors.SURFACE_LIGHT)
        for widget in self.winfo_children():
            if isinstance(widget, tk.Frame):
                widget.config(bg=Colors.SURFACE_LIGHT)
                for child in widget.winfo_children():
                    child.config(bg=Colors.SURFACE_LIGHT)
    
    def _on_leave(self, event) -> None:
        """При выходе мыши."""
        self.config(bg=Colors.SURFACE)
        for widget in self.winfo_children():
            if isinstance(widget, tk.Frame):
                widget.config(bg=Colors.SURFACE)
                for child in widget.winfo_children():
                    child.config(bg=Colors.SURFACE)

class MainWindow:
    """Главное окно приложения."""
    
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Умный список задач")
        self.root.geometry("1000x700")
        self.root.minsize(800, 600)
        self.root.config(bg=Colors.BACKGROUND)
        
        # Инициализация
        self.task_service = TaskService('json')
        self.notification = NotificationManager(root)
        self.i18n = LocalizationManager('ru')
        
        self.current_filter = 'all'
        self.current_sort = 'priority'  # priority, date, status, title
        self.task_widgets = {}
        
        self._create_ui()
        self._refresh_tasks()
        
        # Auto-save
        self._auto_save()
        
        logger.info("Application started")
    
    def _create_ui(self) -> None:
        """Создать пользовательский интерфейс."""
        # Заголовок
        title_frame = tk.Frame(self.root, bg=Colors.PRIMARY, relief=tk.FLAT, bd=0)
        title_frame.pack(fill=tk.X)
        
        tk.Label(
            title_frame,
            text="✨ Умный список задач",
            font=Fonts.TITLE,
            bg=Colors.PRIMARY,
            fg=Colors.TEXT_PRIMARY,
            padx=Spacing.LG,
            pady=Spacing.MD
        ).pack(anchor=tk.W)
        
        # Панель инструментов
        toolbar = tk.Frame(self.root, bg=Colors.SURFACE, relief=tk.FLAT, bd=0)
        toolbar.pack(fill=tk.X, padx=Spacing.MD, pady=Spacing.MD)
        
        # Кнопка новой задачи
        tk.Button(
            toolbar,
            text="✨ Новая задача",
            **ThemeConfig.get_button_style(Colors.SECONDARY, "#000000"),
            command=self._new_task
        ).pack(side=tk.LEFT, padx=(0, Spacing.MD))
        
        # Поиск
        tk.Label(toolbar, text="🔍", **ThemeConfig.get_label_style('normal')).pack(side=tk.LEFT, padx=(0, Spacing.SM))
        self.search_var = tk.StringVar()
        search_entry = tk.Entry(toolbar, **ThemeConfig.get_entry_style(), width=25)
        search_entry.insert(0, "Поиск задач...")
        search_entry.pack(side=tk.LEFT, padx=(0, Spacing.LG))
        
        def on_focus_in(event):
            if search_entry.get() == "Поиск задач...":
                search_entry.delete(0, tk.END)
        
        def on_focus_out(event):
            if search_entry.get() == "":
                search_entry.insert(0, "Поиск задач...")
        
        def on_search_change(event=None):
            self.search_var.set(search_entry.get())
            if hasattr(self, 'tasks_frame'):
                self._refresh_tasks()
        
        search_entry.bind("<FocusIn>", on_focus_in)
        search_entry.bind("<FocusOut>", on_focus_out)
        search_entry.bind("<KeyRelease>", on_search_change)
        
        # Фильтры
        tk.Label(toolbar, text="📋", **ThemeConfig.get_label_style('normal')).pack(side=tk.LEFT, padx=(0, Spacing.SM))
        
        for label, value in [("Все", 'all'), ("Отложено", 'pending'), ("Выполнено", 'completed'), ("Просрочено", 'overdue')]:
            tk.Button(
                toolbar,
                text=label,
                **ThemeConfig.get_button_style(Colors.SURFACE_LIGHT if value != self.current_filter else Colors.PRIMARY, "#000000"),
                command=lambda v=value: self._apply_filter(v)
            ).pack(side=tk.LEFT, padx=(0, Spacing.SM))
        
        # Сортировка
        tk.Label(toolbar, text="🔀", **ThemeConfig.get_label_style('normal')).pack(side=tk.LEFT, padx=(Spacing.LG, Spacing.SM))
        self.sort_var = tk.StringVar(value="priority")
        sort_menu = ttk.Combobox(
            toolbar,
            textvariable=self.sort_var,
            values=["Приоритет", "Дата создания", "Срок выполнения", "Название", "Статус"],
            state="readonly",
            width=15
        )
        sort_menu.pack(side=tk.LEFT, padx=(0, Spacing.MD))
        sort_menu.bind("<<ComboboxSelected>>", lambda e: self._apply_sort())
        
        # Меню действий
        menu_frame = tk.Frame(toolbar, bg=Colors.SURFACE)
        menu_frame.pack(side=tk.RIGHT)
        
        tk.Button(
            menu_frame,
            text="📥 Экспорт",
            **ThemeConfig.get_button_style(Colors.INFO, "#000000"),
            command=self._export_tasks
        ).pack(side=tk.LEFT, padx=(0, Spacing.SM))
        
        tk.Button(
            menu_frame,
            text="📊 Статистика",
            **ThemeConfig.get_button_style(Colors.ACCENT, "#000000"),
            command=self._show_stats
        ).pack(side=tk.LEFT, padx=(0, Spacing.SM))
        
        tk.Button(
            menu_frame,
            text="ℹ️ О программе",
            **ThemeConfig.get_button_style(Colors.SURFACE_LIGHT, "#000000"),
            command=self._show_about
        ).pack(side=tk.LEFT)
        
        # Список задач
        canvas_frame = tk.Frame(self.root, **ThemeConfig.get_frame_style())
        canvas_frame.pack(fill=tk.BOTH, expand=True, padx=Spacing.MD, pady=(0, Spacing.MD))
        
        self.canvas = tk.Canvas(
            canvas_frame,
            bg=Colors.BACKGROUND,
            relief=tk.FLAT,
            bd=0,
            highlightthickness=0
        )
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.config(yscrollcommand=scrollbar.set)
        
        # Стиль скроллбара
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('Vertical.TScrollbar',
                       background=Colors.SURFACE,
                       troughcolor=Colors.BACKGROUND,
                       bordercolor=Colors.BORDER,
                       arrowcolor=Colors.TEXT_SECONDARY,
                       lightcolor=Colors.SURFACE_LIGHT,
                       darkcolor=Colors.SURFACE)
        
        self.tasks_frame = tk.Frame(self.canvas, **ThemeConfig.get_frame_style())
        self.canvas_window = self.canvas.create_window(
            0, 0,
            window=self.tasks_frame,
            anchor=tk.NW
        )
        
        self.tasks_frame.bind("<Configure>",
                             lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        
        def on_canvas_configure(e):
            self.canvas.itemconfig(self.canvas_window, width=e.width)
        
        self.canvas.bind("<Configure>", on_canvas_configure)
        
        # Скролл мышкой
        for widget in [self.canvas, self.tasks_frame]:
            widget.bind_all("<MouseWheel>", self._on_mousewheel)
            widget.bind_all("<Button-4>", self._on_mousewheel)
            widget.bind_all("<Button-5>", self._on_mousewheel)
        
        # Строка состояния
        status_frame = tk.Frame(self.root, bg=Colors.SURFACE, relief=tk.FLAT, bd=0)
        status_frame.pack(fill=tk.X, padx=Spacing.MD, pady=Spacing.SM)
        
        self.status_label = tk.Label(
            status_frame,
            text="Готово",
            font=Fonts.SMALL,
            bg=Colors.SURFACE,
            fg=Colors.TEXT_SECONDARY
        )
        self.status_label.pack(anchor=tk.W)
    
    def _refresh_tasks(self) -> None:
        """Обновить список задач."""
        if not hasattr(self, 'tasks_frame'):
            return
        
        for widget in self.tasks_frame.winfo_children():
            widget.destroy()
        self.task_widgets = {}
        
        search_query = self.search_var.get() if hasattr(self, 'search_var') else ""
        
        if search_query and search_query != "Поиск задач...":
            tasks = self.task_service.search_tasks(search_query)
        elif self.current_filter == 'pending':
            tasks = self.task_service.get_tasks_by_status(TaskStatus.PENDING)
        elif self.current_filter == 'completed':
            tasks = self.task_service.get_tasks_by_status(TaskStatus.COMPLETED)
        elif self.current_filter == 'overdue':
            tasks = self.task_service.get_overdue_tasks()
        else:
            tasks = self.task_service.get_all_tasks()
        
        # Применить сортировку
        tasks = self._sort_tasks(tasks)
        
        if not tasks:
            empty_label = tk.Label(
                self.tasks_frame,
                text="✨ Пока нет задач. Создайте одну!",
                font=Fonts.HEADING,
                bg=Colors.BACKGROUND,
                fg=Colors.TEXT_SECONDARY,
                pady=Spacing.XXL
            )
            empty_label.pack(fill=tk.BOTH, expand=True)
        else:
            for task in tasks:
                task_widget = TaskFrame(
                    self.tasks_frame,
                    task,
                    on_complete=lambda tid=task.task_id: self._complete_task(tid),
                    on_edit=lambda tid=task.task_id: self._edit_task(tid),
                    on_delete=lambda tid=task.task_id: self._delete_task(tid),
                    height=80
                )
                task_widget.pack(fill=tk.X, pady=(0, Spacing.SM))
                self.task_widgets[task.task_id] = task_widget
        
        # Обновить статус
        stats = self.task_service.get_statistics()
        status_text = f"Всего: {stats['total']} | ✅ Выполнено: {stats['completed']} | ⏳ Отложено: {stats['pending']} | 🚨 Просрочено: {stats['overdue']}"
        self.status_label.config(text=status_text)
    
    def _apply_filter(self, filter_type: str) -> None:
        """Применить фильтр."""
        self.current_filter = filter_type
        self._refresh_tasks()
    
    def _apply_sort(self) -> None:
        """Применить сортировку."""
        sort_map = {
            "Приоритет": "priority",
            "Дата создания": "date",
            "Срок выполнения": "due_date",
            "Название": "title",
            "Статус": "status"
        }
        self.current_sort = sort_map.get(self.sort_var.get(), "priority")
        self._refresh_tasks()
    
    def _sort_tasks(self, tasks: list) -> list:
        """Сортировать задачи."""
        if self.current_sort == 'priority':
            return sorted(tasks, key=lambda t: (-t.priority.level, t.created_at))
        elif self.current_sort == 'date':
            return sorted(tasks, key=lambda t: t.created_at, reverse=True)
        elif self.current_sort == 'due_date':
            return sorted(tasks, key=lambda t: (t.due_date or datetime.max, t.created_at))
        elif self.current_sort == 'title':
            return sorted(tasks, key=lambda t: t.title.lower())
        elif self.current_sort == 'status':
            status_order = {TaskStatus.PENDING: 0, TaskStatus.IN_PROGRESS: 1, TaskStatus.COMPLETED: 2, TaskStatus.CANCELLED: 3}
            return sorted(tasks, key=lambda t: status_order.get(t.status, 0))
        return tasks
    
    def _new_task(self) -> None:
        """Создать новую задачу."""
        dialog = TaskDialog(self.root, i18n=self.i18n)
        self.root.wait_window(dialog.window)
        
        if dialog.result:
            try:
                task = self.task_service.create_task(
                    dialog.result['title'],
                    dialog.result['description'],
                    dialog.result['priority'],
                    dialog.result['due_date']
                )
                # Добавить теги
                if dialog.result.get('tags'):
                    for tag in dialog.result['tags']:
                        task.add_tag(tag)
                    self.task_service.storage.save(self.task_service.tasks)
                self.notification.show("✅ Задача создана", f"Задача '{task.title}' успешно добавлена!", Colors.SUCCESS)
                self._refresh_tasks()
                logger.info(f"Task created: {task.task_id}")
            except Exception as e:
                self.notification.show("❌ Ошибка", str(e), Colors.DANGER)
                logger.error(f"Failed to create task: {e}")
    
    def _edit_task(self, task_id: str) -> None:
        """Редактировать задачу."""
        task = self.task_service.get_task(task_id)
        if not task:
            return
        
        dialog = TaskDialog(self.root, task=task, i18n=self.i18n)
        self.root.wait_window(dialog.window)
        
        if dialog.result:
            try:
                self.task_service.update_task(
                    task_id,
                    title=dialog.result['title'],
                    description=dialog.result['description'],
                    priority=dialog.result['priority'],
                    due_date=dialog.result['due_date']
                )
                # Обновить теги
                updated_task = self.task_service.get_task(task_id)
                if updated_task and dialog.result.get('tags') is not None:
                    updated_task.tags = dialog.result['tags']
                    self.task_service.storage.save(self.task_service.tasks)
                self.notification.show("✏️ Задача обновлена", f"Задача '{task.title}' успешно обновлена!", Colors.INFO)
                self._refresh_tasks()
                logger.info(f"Task updated: {task_id}")
            except Exception as e:
                self.notification.show("❌ Ошибка", str(e), Colors.DANGER)
                logger.error(f"Failed to update task: {e}")
    
    def _delete_task(self, task_id: str) -> None:
        """Удалить задачу."""
        task = self.task_service.get_task(task_id)
        if not task:
            return
        
        if messagebox.askyesno("Подтверждение удаления", f"Удалить задачу '{task.title}'?"):
            try:
                self.task_service.delete_task(task_id)
                self.notification.show("🗑️ Задача удалена", "Задача успешно удалена!", Colors.WARNING)
                self._refresh_tasks()
                logger.info(f"Task deleted: {task_id}")
            except Exception as e:
                self.notification.show("❌ Ошибка", str(e), Colors.DANGER)
                logger.error(f"Failed to delete task: {e}")
    
    def _complete_task(self, task_id: str) -> None:
        """Отметить задачу выполненной."""
        task = self.task_service.get_task(task_id)
        if not task:
            return
        
        try:
            if task.status == TaskStatus.COMPLETED:
                task.mark_pending()
            else:
                task.mark_completed()
            
            self.task_service.storage.save(self.task_service.tasks)
            
            if task.status == TaskStatus.COMPLETED:
                self.notification.show("🎉 Задача выполнена", f"Отлично! Задача '{task.title}' выполнена!", Colors.SUCCESS)
            
            self._refresh_tasks()
            logger.info(f"Task status changed: {task_id}")
        except Exception as e:
            self.notification.show("❌ Ошибка", str(e), Colors.DANGER)
            logger.error(f"Failed to complete task: {e}")
    
    def _show_stats(self) -> None:
        """Показать статистику."""
        stats = self.task_service.get_statistics()
        
        stats_window = tk.Toplevel(self.root)
        stats_window.title("📊 Статистика")
        stats_window.geometry("400x300")
        stats_window.config(bg=Colors.BACKGROUND)
        stats_window.transient(self.root)
        stats_window.grab_set()
        
        frame = tk.Frame(stats_window, **ThemeConfig.get_frame_style())
        frame.pack(fill=tk.BOTH, expand=True, padx=Spacing.LG, pady=Spacing.LG)
        
        tk.Label(frame, text="📊 Статистика задач", **ThemeConfig.get_label_style('heading')).pack(anchor=tk.W, pady=(0, Spacing.MD))
        
        stats_data = [
            ("Всего задач", str(stats['total']), Colors.INFO),
            ("✅ Выполнено", str(stats['completed']), Colors.SUCCESS),
            ("⏳ Отложено", str(stats['pending']), Colors.WARNING),
            ("⚙️ В процессе", str(stats['in_progress']), Colors.ACCENT),
            ("🚨 Просрочено", str(stats['overdue']), Colors.DANGER),
        ]
        
        for label, value, color in stats_data:
            row_frame = tk.Frame(frame, bg=Colors.SURFACE, relief=tk.FLAT, bd=0)
            row_frame.pack(fill=tk.X, pady=Spacing.SM)
            
            tk.Label(
                row_frame,
                text=label,
                font=Fonts.NORMAL,
                bg=Colors.SURFACE,
                fg=Colors.TEXT_PRIMARY,
                padx=Spacing.MD,
                pady=Spacing.SM
            ).pack(side=tk.LEFT)
            
            tk.Label(
                row_frame,
                text=value,
                font=Fonts.HEADING,
                bg=Colors.SURFACE,
                fg=color,
                padx=Spacing.MD,
                pady=Spacing.SM
            ).pack(side=tk.RIGHT)
        
        # Прогресс выполнения
        progress_frame = tk.Frame(frame, **ThemeConfig.get_frame_style())
        progress_frame.pack(fill=tk.X, pady=(Spacing.LG, 0))
        
        tk.Label(progress_frame, text="Процент выполнения", **ThemeConfig.get_label_style('normal')).pack(anchor=tk.W)
        
        progress = ttk.Progressbar(
            progress_frame,
            length=350,
            mode='determinate',
            value=stats['completion_rate'],
            maximum=100
        )
        progress.pack(fill=tk.X, pady=Spacing.SM)
        
        tk.Label(
            progress_frame,
            text=f"{stats['completion_rate']:.1f}%",
            font=Fonts.NORMAL,
            **ThemeConfig.get_label_style('normal')
        ).pack(anchor=tk.W)
    
    def _show_about(self) -> None:
        """Показать информацию о приложении."""
        about_window = tk.Toplevel(self.root)
        about_window.title("О программе")
        about_window.geometry("500x600")
        about_window.config(bg=Colors.BACKGROUND)
        about_window.transient(self.root)
        about_window.grab_set()
        
        # Canvas для прокрутки
        canvas = tk.Canvas(about_window, bg=Colors.BACKGROUND, highlightthickness=0)
        scrollbar = ttk.Scrollbar(about_window, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, **ThemeConfig.get_frame_style())
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        frame = scrollable_frame
        frame.pack(fill=tk.BOTH, expand=True, padx=Spacing.LG, pady=Spacing.LG)
        
        # Заголовок
        tk.Label(
            frame,
            text="✨ Умный список задач",
            font=Fonts.TITLE,
            **ThemeConfig.get_label_style('heading')
        ).pack(pady=(0, Spacing.SM))
        
        tk.Label(
            frame,
            text="Smart To-Do Manager",
            font=Fonts.SUBHEADING,
            **ThemeConfig.get_label_style('normal')
        ).pack(pady=(0, Spacing.MD))
        
        # Версия
        tk.Label(
            frame,
            text="Версия 1.1.0",
            font=Fonts.NORMAL,
            **ThemeConfig.get_label_style('normal'),
            fg=Colors.ACCENT
        ).pack(pady=(0, Spacing.LG))
        
        # Описание
        desc_text = (
            "Современное настольное приложение для управления задачами и повышения продуктивности.\n"
            "Создано с использованием Python и библиотеки Tkinter.\n\n"
            "Программа предназначена для организации личных и рабочих задач с удобным интерфейсом,\n"
            "мощными инструментами сортировки и фильтрации, а также подробной статистикой."
        )
        tk.Label(
            frame,
            text=desc_text,
            font=Fonts.SMALL,
            **ThemeConfig.get_label_style('normal'),
            justify=tk.LEFT,
            wraplength=450
        ).pack(pady=(0, Spacing.LG), anchor=tk.W)
        
        # Основные возможности
        tk.Label(
            frame,
            text="Основные возможности:",
            font=Fonts.SUBHEADING,
            **ThemeConfig.get_label_style('subheading')
        ).pack(anchor=tk.W, pady=(0, Spacing.SM))
        
        features_text = (
            "✅ Создание, редактирование и удаление задач\n"
            "📊 Детальная статистика с процентным показателем выполнения\n"
            "🏷️ Система приоритетов: Низкий, Обычный, Высокий, Срочный\n"
            "📅 Установка сроков выполнения задач\n"
            "🔍 Мощный поиск по названию и описанию\n"
            "🔀 Гибкая сортировка: по приоритету, дате, названию, статусу\n"
            "📋 Фильтрация: Все, Отложено, Выполнено, Просрочено\n"
            "🏷️ Система тегов для категоризации задач\n"
            "📋 Дублирование задач одним нажатием\n"
            "📥 Экспорт задач в формат CSV\n"
            "💾 Поддержка нескольких форматов хранения: JSON, XML, Binary\n"
            "🌍 Поддержка русского и английского языков\n"
            "⚡ Автоматическое сохранение каждые 60 секунд\n"
            "🎨 Современный темный интерфейс\n"
            "📝 Подробное логирование всех операций"
        )
        tk.Label(
            frame,
            text=features_text,
            font=Fonts.SMALL,
            **ThemeConfig.get_label_style('normal'),
            justify=tk.LEFT,
            wraplength=450
        ).pack(anchor=tk.W, pady=(0, Spacing.LG))
        
        # Технические детали
        tk.Label(
            frame,
            text="Технические детали:",
            font=Fonts.SUBHEADING,
            **ThemeConfig.get_label_style('subheading')
        ).pack(anchor=tk.W, pady=(0, Spacing.SM))
        
        tech_text = (
            "Язык программирования: Python 3.8+\n"
            "GUI фреймворк: Tkinter\n"
            "Архитектура: Модульная структура с разделением логики и интерфейса\n"
            "Хранение данных: JSON (по умолчанию), XML, Binary\n"
            "Логирование: Ротационные файлы логов"
        )
        tk.Label(
            frame,
            text=tech_text,
            font=Fonts.SMALL,
            **ThemeConfig.get_label_style('normal'),
            justify=tk.LEFT,
            wraplength=450,
            fg=Colors.TEXT_SECONDARY
        ).pack(anchor=tk.W, pady=(0, Spacing.LG))
        
        # Разработчик
        tk.Label(
            frame,
            text="© 2024 Smart To-Do Manager",
            font=Fonts.SMALL,
            **ThemeConfig.get_label_style('normal'),
            fg=Colors.TEXT_SECONDARY
        ).pack(pady=(Spacing.XL, 0))
        
        # Упаковка canvas и scrollbar
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Скролл мышкой
        def on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        
        canvas.bind_all("<MouseWheel>", on_mousewheel)
    
    def _on_mousewheel(self, event) -> None:
        """Скролл колесом мыши."""
        if event.num == 5 or event.delta < 0:
            self.canvas.yview_scroll(1, "units")
        elif event.num == 4 or event.delta > 0:
            self.canvas.yview_scroll(-1, "units")
    
    def _auto_save(self) -> None:
        """Автосохранение."""
        self.task_service.storage.save(self.task_service.tasks)
        self.root.after(60000, self._auto_save)
    
    def _export_tasks(self) -> None:
        """Экспортировать задачи в CSV."""
        from tkinter import filedialog
        import csv
        
        filename = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            title="Сохранить задачи"
        )
        
        if not filename:
            return
        
        try:
            tasks = self.task_service.get_all_tasks()
            with open(filename, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['Название', 'Описание', 'Приоритет', 'Статус', 'Срок', 'Теги', 'Создано', 'Обновлено'])
                for task in tasks:
                    writer.writerow([
                        task.title,
                        task.description,
                        task.priority.display,
                        task.status.display,
                        task.due_date.strftime("%Y-%m-%d") if task.due_date else "",
                        ", ".join(task.tags),
                        task.created_at.strftime("%Y-%m-%d %H:%M"),
                        task.updated_at.strftime("%Y-%m-%d %H:%M")
                    ])
            self.notification.show("✅ Экспорт завершен", f"Задачи экспортированы в {filename}", Colors.SUCCESS)
            logger.info(f"Tasks exported to {filename}")
        except Exception as e:
            self.notification.show("❌ Ошибка", f"Ошибка экспорта: {str(e)}", Colors.DANGER)
            logger.error(f"Failed to export tasks: {e}")
    
    def on_closing(self) -> None:
        """При закрытии."""
        if messagebox.askokcancel("Выход", "Выйти из программы?"):
            self.task_service.storage.save(self.task_service.tasks)
            logger.info("Application closed")
            self.root.destroy()

def main():
    """Главная функция."""
    root = tk.Tk()
    root.protocol("WM_DELETE_WINDOW", lambda: main_window.on_closing())
    main_window = MainWindow(root)
    root.mainloop()

if __name__ == "__main__":
    main()