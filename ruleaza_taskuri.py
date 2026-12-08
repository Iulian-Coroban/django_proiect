import schedule
import time
import django
import os
import sys

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'proiect_magazin.settings')
django.setup()

from magazin import tasks

def run_scheduler():
    schedule.every(2).seconds.do(tasks.task1)
    schedule.every().day.at("00:00").do(tasks.task2)
    while True:
        schedule.run_pending()
        time.sleep(1)

if __name__ == "__main__":
    try:
        run_scheduler()
    except KeyboardInterrupt:
        print("scheduler oprit manual.")
        sys.exit()