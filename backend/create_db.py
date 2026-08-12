import pymysql
import sys

try:
    connection = pymysql.connect(
        host='localhost',
        user='root',
        password='Krishna@2005'
    )
    with connection.cursor() as cursor:
        cursor.execute("CREATE DATABASE IF NOT EXISTS vehicle_monitoring")
        print("Database 'vehicle_monitoring' created successfully.")
    connection.commit()
    connection.close()
except Exception as e:
    print(f"Error: {e}")
    sys.exit(1)
