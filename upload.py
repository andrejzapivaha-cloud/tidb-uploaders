import psycopg2
import csv
import glob
import os
from io import StringIO

DB_HOST = "20y3cve02hl2cop8.gateway01.us-east-1.prod.aws.pg.tidbcloud.com" 
DB_PORT = "5432"
DB_USER = "20y3cve02hl2cop8.postgres"
DB_PASS = "vh-Lb2tZmYeqsKSjPFkbfCQys1TcMhuc" 
DB_NAME = "postgres"

# Ищем все скачанные CSV файлы
files = sorted(glob.glob("*.csv"))

if not files:
    print("❌ Файлы не найдены!")
    exit()

print(f"📂 Найдено {len(files)} файлов для загрузки.")

try:
    conn = psycopg2.connect(host=DB_HOST, port=DB_PORT, user=DB_USER, password=DB_PASS, dbname=DB_NAME, sslmode='require')
    cursor = conn.cursor()
    
    total_uploaded = 0

    for file_path in files:
        print(f"🚀 Читаю: {file_path}")
        count = 0
        
        buffer = StringIO()
        writer = csv.writer(buffer, delimiter='\t', quoting=csv.QUOTE_NONE, escapechar='\\')

        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            reader = csv.reader(f, delimiter=';', quotechar='"', skipinitialspace=True)
            
            for row in reader:
                # Пропускаем заголовок
                if row and "ФИО" in str(row[0]): continue
                
                if len(row) < 8:
                    row = row + [''] * (8 - len(row))
                elif len(row) > 8:
                    row = row[:7] + [' '.join(row[7:])]
                
                clean_row = [str(col).replace('\n', ' ').replace('\r', ' ').replace('\t', ' ').replace('"', '').strip() for col in row[:8]]
                writer.writerow(clean_row)
                count += 1
                
                # Отправляем пачками по 50к
                if count % 50000 == 0:
                    buffer.seek(0)
                    cursor.copy_expert("COPY public.gosuslugi (fio, birth_date, phone, email, passport, inn, snils, address) FROM STDIN WITH (FORMAT CSV, DELIMITER '\t')", buffer)
                    conn.commit()
                    print(f"  ✅ {count} строк из {file_path}...")
                    total_uploaded += 50000
                    buffer = StringIO()
                    writer = csv.writer(buffer, delimiter='\t', quoting=csv.QUOTE_NONE, escapechar='\\')
        
        # Остатки
        if count % 50000 != 0:
            buffer.seek(0)
            cursor.copy_expert("COPY public.gosuslugi (fio, birth_date, phone, email, passport, inn, snils, address) FROM STDIN WITH (FORMAT CSV, DELIMITER '\t')", buffer)
            conn.commit()
            total_uploaded += (count % 50000)

        print(f"✅ Файл {file_path} завершен.")

    print(f"\n🎉 ВСЁ ГОТОВО! Всего загружено: {total_uploaded} строк.")
    conn.close()
except Exception as e:
    print(f"❌ Ошибка: {e}")
