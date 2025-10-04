# Banking Data Warehouse with Airflow and Docker

Welcome to the **Banking Data Warehouse with Airflow and Docker** repository! This project provides a complete solution for building a banking data warehouse using **Apache Airflow** for ETL workflows, **Docker** for containerized orchestration, and **PostgreSQL** as the database engine. It also includes exploratory data analysis using Jupyter Notebook and follows a clean star schema design.

## Overview
- **Purpose**: Automate ETL processes and build a star schema data warehouse for banking analytics.
- **Technologies**: Python, Docker, Airflow, PostgreSQL, Matplotlib.
- **Status**: In development (Last updated: October 04, 2025, 05:20 PM EEST).

## Project Structure

```
banking-dwh-with-airflow/
│
├── ETL/
│   └── ETL_pipline.py
│
├── SQL/
│   └── DWH_script_creation.sql
    └── DWH schema.png
│
├── docker/
│   ├── docker-compose.yaml
│   ├── Dockerfile 
│   ├── dags/
│   │   └── banking_pipline_dag.py
        └── Screenshot of DAG.png
│   ├── logs/
│   └── plugins/
│
├── analysis/
│   └── EDA.ipynb
│
├── DATA/
│   ├── customers.json
│   └── Banking_Analytics_Dataset.xlsx
│
├── requirements.txt
├── .gitignore
└── README.md
```

## Prerequisites
Make sure the following are installed:

- Docker & Docker Compose  
- PostgreSQL (local or via Docker)
- Python 3.8+
- `pip` package manager

## 1. Clone the Repository

```bash
git clone https://github.com/sayedessam28/banking-dwh-with-airflow.git
cd banking-dwh-with-airflow
```

## 2. (Optional) Create a Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate   # On Windows: venv\Scriptsctivate
pip install -r requirements.txt
```

## 3. Set Up PostgreSQL

If you're using a **local PostgreSQL**, update the credentials in:
- `ETL/ETL_pipline.py`
- Airflow connection settings (via UI)

To create the DWH schema manually:

```bash
psql -U <username> -d <database> -f SQL/DWH_script_creation.sql
```

If PostgreSQL is included in `docker-compose.yaml`, it will start automatically.

## Running Airflow & ETL with Docker

### 1. Build and Start Containers

From the `docker/` directory:

```bash
docker-compose up --build -d
```

This launches:
- Airflow Scheduler  
- Airflow Webserver  
- Airflow Worker  
- (Optional) PostgreSQL  

### 2. Access Airflow UI

Open in your browser:

```
http://localhost:8080
```

Default credentials:
- **Username**: airflow  
- **Password**: airflow

### 3. Trigger the ETL DAG

- Go to the **DAGs** tab
- Locate: `banking_pipline_dag`
- Turn it **ON** or trigger manually

DAG location:

```
docker/dags/banking_pipline_dag.py
```

## Star Schema Design

The Data Warehouse follows a **Star Schema** model for analytics.

### Fact Table
Contains measurable banking data (transactions, balances, amounts).

### Dimension Tables
- Customers  
- Accounts  
- Time  
- Transactions  
- Loans
- Cards
- Support Calls
Defined in:

```
SQL/DWH_script_creation.sql
```

## Exploratory Data Analysis (EDA)

Explore the dataset using:

```
analysis/EDA.ipynb
```

Includes:
- Data distributions  
- Transaction trends  
- Customer attributes  
- Matplotlib visualizations  

Run locally or in a Jupyter-enabled container.

## Running ETL Without Airflow

For local testing:

```bash
python ETL/ETL_pipline.py
```

Ensure:
- Dependencies are installed
- PostgreSQL connection is valid

## Logs and Monitoring

Airflow logs are located in:

```
docker/logs/
```

You can also monitor execution through the Airflow UI.

## Future Enhancements

Planned improvements:
- Incremental loads (CDC)
- SCD Type 1 & Type 2
- Data quality checks (Great Expectations)
- BI integration (Power BI, Superset)
- Deployment to Kubernetes or ECS

## Contributing

Contributions are welcome!

1. Fork the repo  
2. Create a new branch  
3. Commit your changes  
4. Open a Pull Request

## Contact

**Author**: Elsayed Essam  
**GitHub**: https://github.com/sayedessam28  
**Email**: *saidessam228@gmail.com*
