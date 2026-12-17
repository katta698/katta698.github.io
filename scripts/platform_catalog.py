"""Expected reader coverage, shared by the generator and offline checks."""
GROUPS = {
    'Data platforms': ['Databricks','Snowflake','Microsoft Fabric','BigQuery','Amazon Redshift'],
    'Relational databases': ['Oracle Database','SQL Server','PostgreSQL','MySQL','MariaDB','SQLite','CockroachDB','TimescaleDB'],
    'Cloud databases': ['Amazon Aurora','Amazon RDS','Amazon DynamoDB','Amazon Neptune','Azure SQL Database','Azure Cosmos DB','Cloud SQL','Cloud Spanner','AlloyDB','Cloud Firestore'],
    'NoSQL, graphs & search': ['Redis','MongoDB','Apache Cassandra','Elastic','Neo4j'],
    'Analytics engines': ['DuckDB','ClickHouse','Trino','Apache Spark'],
    'AI & vector databases': ['Pinecone','Weaviate','Qdrant','Milvus'],
    'Streaming & orchestration': ['Apache Kafka','Confluent','Apache Flink','Apache Airflow','Dagster','Airbyte','Fivetran'],
    'Transformation & quality': ['dbt Core','Great Expectations'],
    'Data formats': ['Apache Iceberg','Apache Hudi','Delta Lake'],
    'Business intelligence': ['Power BI','Tableau','Looker'],
}
NAMES = {p for group in GROUPS.values() for p in group}
