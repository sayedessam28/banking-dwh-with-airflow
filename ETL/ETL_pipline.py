#!/home/sayed/my_venv/bin/python3
import pandas as pd
import datetime
from sqlalchemy import create_engine, text
import logging
import json
import psycopg2
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def db_connection():
    try:
        db_user = 'postgres'
        db_password = '123'
        db_host = 'host.docker.internal'
        db_port = '5432'
        db_name = 'postgres'
        connection_string = f'postgresql+psycopg2://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}'
        engine = create_engine(connection_string)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        logging.info("Database connection established")
        return engine
    except Exception as e:
        logging.error(f'There is an error when connecting DB: {e}')
        raise

def get_time_id(engine, date):
    try:
        date = pd.to_datetime(date, errors="coerce")
        if pd.isna(date):
            logging.warning(f"Invalid date: {date}")
            return None
        date = date.date()
        
        with engine.connect() as conn:
            query = text("SELECT date_id FROM main.dim_time WHERE full_date = :date")
            result = conn.execute(query, {"date": date})
            row = result.fetchone()
            if row:
                return int(row[0])
            else:
                logging.warning(f"No time_id found for date: {date}")
                return None
    except Exception as e:
        logging.error(f"Error in get_time_id: {e}")
        return None


def extract_data_from_excel(excel_path):
    try:
        data = {
            'accounts': pd.read_excel(excel_path, sheet_name='Accounts'),
            'transactions': pd.read_excel(excel_path, sheet_name='Transactions'),
            'cards': pd.read_excel(excel_path, sheet_name='Cards'),
            'support_calls': pd.read_excel(excel_path, sheet_name='SupportCalls'),
            'loans': pd.read_excel(excel_path, sheet_name='Loans')
        }
        logging.info('Data extracted from Excel successfully')
        return data
    except FileNotFoundError:
        logging.error(f"Excel file not found {excel_path}")
        raise
    except Exception as e:
        logging.error(f'There is an error when extracting data from Excel: {e}')
        raise

def extract_json_data(json_path):
    try:
        with open(json_path, 'r') as file:
            data = json.load(file)
        customers = pd.DataFrame(data)
        logging.info('Data extracted successfully from JSON file')
        return customers
    except FileNotFoundError:
        logging.error(f"JSON file not found: {json_path}")
        raise
    except Exception as e:
        logging.error(f'There is an error when extracting customer data from JSON file: {e}')
        raise

def transform_customers(customers):
    customers = customers.dropna(subset=['CustomerID', 'FirstName', 'LastName', 'Email'])
    customers = customers.drop_duplicates(subset=['CustomerID'], keep='first')
    customers['first_name'] = customers['FirstName'].str.strip().str.title()
    customers['last_name'] = customers['LastName'].str.strip().str.title()
    customers['email'] = customers['Email'].str.lower()
    customers['JoinDate'] = pd.to_datetime(customers['JoinDate'], errors="coerce").dt.date
    customers = customers[['CustomerID', 'first_name', 'last_name', 'Phone', 'email', 'Address', 'JoinDate']]
    customers.columns = ['customer_id', 'first_name', 'last_name', 'phone', 'email', 'address', 'join_date']
    return customers

def transform_accounts(accounts):
    accounts = accounts.dropna(subset=['AccountID', 'CustomerID', 'AccountType'])
    accounts = accounts.drop_duplicates(subset=['AccountID'], keep='first')
    accounts['account_type'] = accounts['AccountType'].str.strip().str.title()
    accounts['balance'] = accounts['Balance'].astype(float)
    accounts['CreatedDate'] = pd.to_datetime(accounts['CreatedDate'], errors="coerce").dt.date
    accounts = accounts[['AccountID', 'CustomerID', 'account_type', 'balance', 'CreatedDate']]
    accounts.columns = ['account_id', 'customer_id', 'account_type', 'balance', 'created_date']
    return accounts

def transform_transactions(transactions, accounts):
    transactions = transactions.dropna(subset=['TransactionID', 'AccountID', 'TransactionType'])
    transactions = transactions.drop_duplicates(subset=['TransactionID'], keep='first')
    transactions['transaction_type'] = transactions['TransactionType'].str.strip().str.title()
    transactions['amount'] = transactions['Amount'].astype(float)
    transactions['TransactionDate'] = pd.to_datetime(transactions['TransactionDate'], errors="coerce").dt.date
    transactions = transactions[['TransactionID', 'AccountID', 'transaction_type', 'amount', 'TransactionDate']]
    transactions.columns = ['transaction_id', 'account_id', 'transaction_type', 'amount', 'transaction_date']
    transactions = transactions.merge(accounts[['account_id', 'customer_id']], on='account_id', how='left')
    return transactions

def transform_loans(loans, accounts):
    loans = loans.dropna(subset=['LoanID', 'CustomerID', 'LoanType'])
    loans = loans.drop_duplicates(subset=['LoanID'], keep='first')
    loans['loan_type'] = loans['LoanType'].str.strip().str.title()
    loans['loan_amount'] = loans['LoanAmount'].astype(float)
    loans['interest_rate'] = loans['InterestRate'].astype(float)
    loans['LoanStartDate'] = pd.to_datetime(loans['LoanStartDate'], errors="coerce").dt.date
    loans['LoanEndDate'] = pd.to_datetime(loans['LoanEndDate'], errors="coerce").dt.date
    loans = loans[['LoanID', 'CustomerID', 'loan_type', 'loan_amount', 'interest_rate', 'LoanStartDate', 'LoanEndDate']]
    loans.columns = ['loan_id', 'customer_id', 'loan_type', 'loan_amount', 'interest_rate', 'loan_start_date', 'loan_end_date']
    loans = loans.merge(accounts[['account_id', 'customer_id']], on='customer_id', how='left')
    return loans

def transform_cards(cards, accounts):
    cards = cards.dropna(subset=['CardType', 'CardNumber', 'IssuedDate', 'ExpirationDate'])
    cards = cards.drop_duplicates(subset=['CardID'], keep='first')
    cards['card_type'] = cards['CardType'].str.strip().str.title()
    cards['card_number'] = cards['CardNumber'].astype(str)
    cards['IssuedDate'] = pd.to_datetime(cards['IssuedDate'], errors="coerce").dt.date
    cards['ExpirationDate'] = pd.to_datetime(cards['ExpirationDate'], errors="coerce").dt.date
    cards = cards[['CardID', 'CustomerID', 'card_type', 'card_number', 'IssuedDate', 'ExpirationDate']]
    cards.columns = ['card_id', 'customer_id', 'card_type', 'card_number', 'issued_date', 'expiration_date']
    cards = cards.merge(accounts[['account_id', 'customer_id']], on='customer_id', how='left')
    return cards

def transform_support_calls(support_calls, accounts):
    support_calls = support_calls.dropna(subset=['CallID', 'CustomerID', 'CallDate', 'IssueType'])
    support_calls = support_calls.drop_duplicates(subset=['CallID'], keep='first')
    support_calls['issue_type'] = support_calls['IssueType'].str.strip().str.title()
    support_calls['resolved'] = support_calls['Resolved'].map({'Yes': True, 'No': False})
    support_calls['CallDate'] = pd.to_datetime(support_calls['CallDate'], errors="coerce").dt.date
    support_calls = support_calls[['CallID', 'CustomerID', 'CallDate', 'issue_type', 'resolved']]
    support_calls.columns = ['call_id', 'customer_id', 'call_date', 'issue_type', 'resolved']
    support_calls = support_calls.merge(accounts[['account_id', 'customer_id']], on='customer_id', how='left')
    return support_calls

def transform_fact_table(accounts, transactions, cards, support_calls, loans, engine):
    try:
        transaction_count = transactions.groupby('account_id').size().to_dict()
        support_call_freq = support_calls.groupby('customer_id').size().to_dict()

        fact_data = []

        # Accounts
        for _, row in accounts.iterrows():
            time_id = get_time_id(engine, row['created_date'])
            if time_id is None:
                logging.warning(f"Skipping account {row['account_id']} due to missing time_id")
                continue
            fact_data.append({
                'customer_id': row['customer_id'],
                'account_id': row['account_id'],
                'transaction_id': None,
                'loan_id': None,
                'card_id': None,
                'support_call_id': None,
                'time_id': time_id,
                'amount': row['balance'],
                'interest_amount': None,
                'call_duration': None,
                'transaction_count': transaction_count.get(row['account_id'], 0),
                'account_age_days': (datetime.date.today() - row['created_date']).days if pd.notna(row['created_date']) else None,
                'support_call_frequency': support_call_freq.get(row['customer_id'], 0),
                'activity_type': 'Account Creation',
                'status': 'Completed'
            })

        # Transactions
        for _, row in transactions.iterrows():
            time_id = get_time_id(engine, row['transaction_date'])
            if time_id is None:
                logging.warning(f"Skipping transaction {row['transaction_id']} due to missing time_id")
                continue
            fact_data.append({
                'customer_id': row['customer_id'],
                'account_id': row['account_id'],
                'transaction_id': row['transaction_id'],
                'loan_id': None,
                'card_id': None,
                'support_call_id': None,
                'time_id': time_id,
                'amount': row['amount'],
                'interest_amount': None,
                'call_duration': None,
                'transaction_count': transaction_count.get(row['account_id'], 0),
                'account_age_days': None,
                'support_call_frequency': None,
                'activity_type': 'Transaction',
                'status': 'Completed'
            })

        # Loans
        for _, row in loans.iterrows():
            time_id = get_time_id(engine, row['loan_start_date'])
            if time_id is None:
                logging.warning(f"Skipping loan {row['loan_id']} due to missing time_id")
                continue
            start = pd.to_datetime(row['loan_start_date'], errors="coerce")
            end = pd.to_datetime(row['loan_end_date'], errors="coerce")
            if pd.notna(start) and pd.notna(end):
                interest = (row['loan_amount'] * (row['interest_rate'] / 100) *
                           ((end - start).days / 365))
            else:
                interest = None
            fact_data.append({
                'customer_id': row['customer_id'],
                'account_id': row['account_id'],
                'transaction_id': None,
                'loan_id': row['loan_id'],
                'card_id': None,
                'support_call_id': None,
                'time_id': time_id,
                'amount': row['loan_amount'],
                'interest_amount': round(interest, 2) if interest is not None else None,
                'call_duration': None,
                'transaction_count': None,
                'account_age_days': None,
                'support_call_frequency': None,
                'activity_type': 'Loan',
                'status': 'Active' if pd.notna(end) and end.date() > datetime.datetime.now().date() else 'Completed'
            })

        # Cards
        for _, row in cards.iterrows():
            time_id = get_time_id(engine, row['issued_date'])
            if time_id is None:
                logging.warning(f"Skipping card {row['card_id']} due to missing time_id")
                continue
            fact_data.append({
                'customer_id': row['customer_id'],
                'account_id': row['account_id'],
                'transaction_id': None,
                'loan_id': None,
                'card_id': row['card_id'],
                'support_call_id': None,
                'time_id': time_id,
                'amount': None,
                'interest_amount': None,
                'call_duration': None,
                'transaction_count': None,
                'account_age_days': None,
                'support_call_frequency': support_call_freq.get(row['customer_id'], 0),
                'activity_type': 'Card Issue',
                'status': 'Completed'
            })

        # Support Calls
        for _, row in support_calls.iterrows():
            time_id = get_time_id(engine, row['call_date'])
            if time_id is None:
                logging.warning(f"Skipping support call {row['call_id']} due to missing time_id")
                continue
            fact_data.append({
                'customer_id': row['customer_id'],
                'account_id': row['account_id'],
                'transaction_id': None,
                'loan_id': None,
                'card_id': None,
                'support_call_id': row['call_id'],
                'time_id': time_id,
                'amount': None,
                'interest_amount': None,
                'call_duration': None,
                'transaction_count': None,
                'account_age_days': None,
                'support_call_frequency': support_call_freq.get(row['customer_id'], 0),
                'activity_type': 'Support Call',
                'status': 'Resolved' if row['resolved'] else 'Unresolved'
            })

        df_fact = pd.DataFrame(fact_data)
        logging.info(f"Transformed {len(df_fact)} fact records")
        return df_fact
    except Exception as e:
        logging.error(f"Error in transforming fact table: {e}")
        raise

def run_transform(excel_sheets, customers, engine):
    try:
        transformed_customers = transform_customers(customers)
        transformed_accounts = transform_accounts(excel_sheets['accounts'])
        transformed_transactions = transform_transactions(excel_sheets['transactions'], transformed_accounts)
        transformed_loans = transform_loans(excel_sheets['loans'], transformed_accounts)
        transformed_cards = transform_cards(excel_sheets['cards'], transformed_accounts)
        transformed_support_calls = transform_support_calls(excel_sheets['support_calls'], transformed_accounts)

        transformed_fact = transform_fact_table(
            transformed_accounts,
            transformed_transactions,
            transformed_cards,
            transformed_support_calls,
            transformed_loans,
            engine
        )

        return {
            'customers': transformed_customers,
            'accounts': transformed_accounts,
            'transactions': transformed_transactions,
            'loans': transformed_loans,
            'cards': transformed_cards,
            'support_calls': transformed_support_calls,
            'fact': transformed_fact
        }
    except Exception as e:
        logging.error(f"Error in run_transform: {e}")
        raise


import pandas as pd
import numpy as np
import logging
from sqlalchemy import create_engine, text

def get_existing_ids(engine, table_name, id_column, schema="main"):
    try:
        with engine.connect() as conn:
            query = text(f"SELECT {id_column} FROM {schema}.{table_name}")
            result = conn.execute(query).fetchall()
            return [row[0] for row in result]
    except Exception as e:
        logging.error(f"Error fetching existing IDs from {table_name}: {e}")
        return []

def load_data(transformed_data, engine):
    """
    Load data into PostgreSQL (schema=main) using SQLAlchemy with ON CONFLICT
    """
    try:
        # Get existing IDs
        existing_customer_ids = get_existing_ids(engine, 'dim_customers', 'customer_id', schema="main")
        existing_account_ids = get_existing_ids(engine, 'dim_accounts', 'account_id', schema="main")
        existing_transaction_ids = get_existing_ids(engine, 'dim_transactions', 'transaction_id', schema="main")
        existing_loan_ids = get_existing_ids(engine, 'dim_loans', 'loan_id', schema="main")
        existing_card_ids = get_existing_ids(engine, 'dim_cards', 'card_id', schema="main")
        existing_call_ids = get_existing_ids(engine, 'dim_support_calls', 'call_id', schema="main")
        existing_time_ids = get_existing_ids(engine, 'dim_time', 'date_id', schema="main")

        # Remove duplicates in transformed data
        transformed_data['customers'] = transformed_data['customers'].drop_duplicates(subset=['customer_id'])
        transformed_data['accounts'] = transformed_data['accounts'].drop_duplicates(subset=['account_id'])
        transformed_data['transactions'] = transformed_data['transactions'].drop_duplicates(subset=['transaction_id'])
        transformed_data['loans'] = transformed_data['loans'].drop_duplicates(subset=['loan_id'])
        transformed_data['cards'] = transformed_data['cards'].drop_duplicates(subset=['card_id'])
        transformed_data['support_calls'] = transformed_data['support_calls'].drop_duplicates(subset=['call_id'])
        fact_to_load = transformed_data['fact'].drop_duplicates()

        # Clean data types for all tables
        for table in ['customers', 'accounts', 'transactions', 'loans', 'cards', 'support_calls']:
            transformed_data[table] = transformed_data[table].replace([np.nan, None], None)
            # Convert ID columns to Int64
            id_column = f"{table[:-1]}_id" if table != 'support_calls' else 'call_id'
            if id_column in transformed_data[table].columns:
                transformed_data[table][id_column] = pd.to_numeric(transformed_data[table][id_column], errors='coerce').astype('Int64')

        # Clean data types for fact_financial
        integer_columns = ['customer_id', 'account_id', 'transaction_id', 'loan_id', 'card_id', 'support_call_id', 'time_id', 'transaction_count', 'account_age_days', 'support_call_frequency']
        for col in integer_columns:
            if col in fact_to_load.columns:
                # Convert to Int64, replace NaN with None, and ensure values are within INTEGER range
                fact_to_load[col] = pd.to_numeric(fact_to_load[col], errors='coerce').astype('Int64')
                fact_to_load[col] = fact_to_load[col].apply(lambda x: x if pd.isna(x) or (-2147483648 <= x <= 2147483647) else None)
                # Log non-null values for debugging
                non_null_values = fact_to_load[col].dropna()
                if not non_null_values.empty:
                    logging.info(f"Column {col} values: {non_null_values.head().tolist()}")

        # Replace NaN/None with None for other columns
        fact_to_load = fact_to_load.replace([np.nan, None], None)

        # Filter new data
        customers_to_load = transformed_data['customers'][
            ~transformed_data['customers']['customer_id'].isin(existing_customer_ids)
        ]
        accounts_to_load = transformed_data['accounts'][
            ~transformed_data['accounts']['account_id'].isin(existing_account_ids)
        ]
        transactions_to_load = transformed_data['transactions'][
            ~transformed_data['transactions']['transaction_id'].isin(existing_transaction_ids)
        ]
        loans_to_load = transformed_data['loans'][
            ~transformed_data['loans']['loan_id'].isin(existing_loan_ids)
        ]
        cards_to_load = transformed_data['cards'][
            ~transformed_data['cards']['card_id'].isin(existing_card_ids)
        ]
        support_calls_to_load = transformed_data['support_calls'][
            ~transformed_data['support_calls']['call_id'].isin(existing_call_ids)
        ]

        # Use SQLAlchemy with ON CONFLICT DO NOTHING
        with engine.begin() as conn:  # Automatically handles commit/rollback
            if not customers_to_load.empty:
                for _, row in customers_to_load.iterrows():
                    conn.execute(
                        text("""
                        INSERT INTO main.dim_customers (customer_id, first_name, last_name, phone, email, address, join_date)
                        VALUES (:customer_id, :first_name, :last_name, :phone, :email, :address, :join_date)
                        ON CONFLICT (customer_id) DO NOTHING
                        """),
                        row.to_dict()
                    )

            if not accounts_to_load.empty:
                for _, row in accounts_to_load.iterrows():
                    conn.execute(
                        text("""
                        INSERT INTO main.dim_accounts (account_id, account_type, balance, created_date)
                        VALUES (:account_id, :account_type, :balance, :created_date)
                        ON CONFLICT (account_id) DO NOTHING
                        """),
                        row.to_dict()
                    )

            if not transactions_to_load.empty:
                for _, row in transactions_to_load.iterrows():
                    conn.execute(
                        text("""
                        INSERT INTO main.dim_transactions (transaction_id, transaction_type, amount, transaction_date)
                        VALUES (:transaction_id, :transaction_type, :amount, :transaction_date)
                        ON CONFLICT (transaction_id) DO NOTHING
                        """),
                        row.to_dict()
                    )

            if not loans_to_load.empty:
                for _, row in loans_to_load.iterrows():
                    conn.execute(
                        text("""
                        INSERT INTO main.dim_loans (loan_id, loan_type, loan_amount, interest_rate, loan_start_date, loan_end_date)
                        VALUES (:loan_id, :loan_type, :loan_amount, :interest_rate, :loan_start_date, :loan_end_date)
                        ON CONFLICT (loan_id) DO NOTHING
                        """),
                        row.to_dict()
                    )

            if not cards_to_load.empty:
                for _, row in cards_to_load.iterrows():
                    conn.execute(
                        text("""
                        INSERT INTO main.dim_cards (card_id, card_type, card_number, issued_date, expiration_date)
                        VALUES (:card_id, :card_type, :card_number, :issued_date, :expiration_date)
                        ON CONFLICT (card_id) DO NOTHING
                        """),
                        row.to_dict()
                    )

            if not support_calls_to_load.empty:
                for _, row in support_calls_to_load.iterrows():
                    conn.execute(
                        text("""
                        INSERT INTO main.dim_support_calls (call_id, call_date, issue_type, resolved)
                        VALUES (:call_id, :call_date, :issue_type, :resolved)
                        ON CONFLICT (call_id) DO NOTHING
                        """),
                        row.to_dict()
                    )

            if not fact_to_load.empty:
                for _, row in fact_to_load.iterrows():
                    # Log row for debugging
                    logging.info(f"Inserting fact_financial row: {row.to_dict()}")
                    conn.execute(
                        text("""
                        INSERT INTO main.fact_financial (customer_id, account_id, transaction_id, loan_id, card_id, support_call_id, time_id, amount, interest_amount, call_duration, transaction_count, account_age_days, support_call_frequency, activity_type, status)
                        VALUES (:customer_id, :account_id, :transaction_id, :loan_id, :card_id, :support_call_id, :time_id, :amount, :interest_amount, :call_duration, :transaction_count, :account_age_days, :support_call_frequency, :activity_type, :status)
                        ON CONFLICT DO NOTHING
                        """),
                        row.to_dict()
                    )

        logging.info("Data loaded into PostgreSQL (schema=main) successfully")

    except Exception as e:
        logging.error(f"Error in loading data: {e}")
        raise


