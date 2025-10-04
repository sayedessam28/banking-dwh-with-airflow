#!/home/sayed/my_venv/bin/python3
import sys
import os
sys.path.append('/opt/airflow/ETL')    

from ETL_pipline import extract_data_from_excel, extract_json_data, run_transform, load_data, db_connection
from airflow import DAG
from airflow.operators.python import PythonOperator
from datetime import datetime
import pandas as pd
import logging

TMP_DIR = "/opt/airflow/tmp"
os.makedirs(TMP_DIR, exist_ok=True)

logger = logging.getLogger(__name__)

with DAG(
    dag_id="etl_banking_dag",
    start_date=datetime(2025, 8, 21),
    schedule_interval="@daily",
    catchup=False,
    tags=["etl", "banking"]
) as dag:
    

    def extract_excel_task_function(**context):
        try:
            excel_path = "/opt/airflow/Data/Banking_Analytics_Dataset(1).xlsx"
            logger.info(f"Starting Excel extraction from {excel_path}")
            data = extract_data_from_excel(excel_path)
            
            # Save to temporary pickle files to avoid large XCom
            for sheet, df in data.items():
                pickle_path = f"{TMP_DIR}/{sheet}.pkl"
                df.to_pickle(pickle_path)
                logger.info(f"Saved {sheet} with {len(df)} rows to {pickle_path}")
            
            logger.info("Excel data extraction completed successfully")
            return "excel_data_saved"
        except Exception as e:
            logger.error(f"Error in extract_excel_task: {e}")
            raise
    

    def extract_json_task_function(**context):
        try:
            json_path = "/opt/airflow/Data/customers.json"
            logger.info(f"Starting JSON extraction from {json_path}")
            json_data = extract_json_data(json_path)
            
            pickle_path = f"{TMP_DIR}/customers.pkl"
            json_data.to_pickle(pickle_path)
            logger.info(f"Saved customers with {len(json_data)} rows to {pickle_path}")
            
            logger.info("JSON data extraction completed successfully")
            return "json_data_saved"
        except Exception as e:
            logger.error(f"Error in extract_json_task: {e}")
            raise
    

    def transform_task_function(**context):
        try:
            logger.info("Starting transformation process")
            
            # Load temp pickles instead of using XCom
            excel_sheets = {}
            for sheet in ['accounts', 'transactions', 'cards', 'support_calls', 'loans']:
                pickle_path = f"{TMP_DIR}/{sheet}.pkl"
                excel_sheets[sheet] = pd.read_pickle(pickle_path)
                logger.info(f"Loaded {sheet} with {len(excel_sheets[sheet])} rows")
            
            customers_path = f"{TMP_DIR}/customers.pkl"
            customers = pd.read_pickle(customers_path)
            logger.info(f"Loaded customers with {len(customers)} rows")
            
            # Get database connection
            engine = db_connection()
            
            # Transform data
            transformed_data = run_transform(excel_sheets, customers, engine)
            
            # Save transformed data as pickles
            for key, df in transformed_data.items():
                pickle_path = f"{TMP_DIR}/{key}_transformed.pkl"
                df.to_pickle(pickle_path)
                logger.info(f"Saved transformed {key} with {len(df)} rows")
            
            logger.info("Transformation completed successfully")
            return "transformation_completed"
        except Exception as e:
            logger.error(f"Error in transform_task: {e}")
            raise
    

    def load_task_function(**context):
        try:
            logger.info("Starting data loading process")
            
            # Get database connection
            engine = db_connection()
            
            # Load transformed pickles
            transformed_data = {}
            for key in ['customers', 'accounts', 'transactions', 'cards', 'support_calls', 'loans', 'fact']:
                pickle_path = f"{TMP_DIR}/{key}_transformed.pkl"
                transformed_data[key] = pd.read_pickle(pickle_path)
                logger.info(f"Loaded transformed {key} with {len(transformed_data[key])} rows")
            
            # Load data to database
            load_data(transformed_data, engine)
            
            logger.info("Data loading completed successfully")
            return "load_completed"
        except Exception as e:
            logger.error(f"Error in load_task: {e}")
            raise

    def cleanup_task_function(**context):
        try:
            logger.info("Starting cleanup process")
            import glob
            
            # Remove all pickle files
            pickle_files = glob.glob(f"{TMP_DIR}/*.pkl")
            for file in pickle_files:
                try:
                    os.remove(file)
                    logger.info(f"Removed {file}")
                except Exception as e:
                    logger.warning(f"Could not remove {file}: {e}")
            
            logger.info("Cleanup completed successfully")
            return "cleanup_completed"
        except Exception as e:
            logger.error(f"Error in cleanup_task: {e}")

    extract_excel_task = PythonOperator(
        task_id="extract_excel_data",
        python_callable=extract_excel_task_function,
    )

    extract_json_task = PythonOperator(
        task_id="extract_json_data",
        python_callable=extract_json_task_function,
    )

    transform_task = PythonOperator(
        task_id="transform_data",
        python_callable=transform_task_function,
    )

    load_task = PythonOperator(
        task_id="load_data",
        python_callable=load_task_function,
    )

    cleanup_task = PythonOperator(
        task_id="cleanup_temp_files",
        python_callable=cleanup_task_function,
        trigger_rule='all_done'  
    )

    [extract_excel_task, extract_json_task] >> transform_task >> load_task >> cleanup_task