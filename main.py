"""Point d'entrée : python main.py"""
from src.config import DB_PATH, PROFILE_DIR
from src.controller.app_controller import AppController
from src.model.database import Database
from src.view.main_window import MainWindow


def main():
    db = Database(DB_PATH)
    view = MainWindow()
    controller = AppController(db, view, PROFILE_DIR)
    view.set_controller(controller)
    view.after(100, controller.start)   # laisse la fenêtre s'afficher avant la fenêtre de profil
    try:
        view.mainloop()
    finally:
        db.close()


if __name__ == "__main__":
    main()
