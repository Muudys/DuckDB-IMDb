import sys
from config import logger
from database import DatabaseManager
from extractor import Extractor
from transformer import Transformer
from analyzer import Analyzer

def main():
    logger.info("=======================================================================")
    logger.info(" PDBS Projekt: Pokročilá datová integrace (ETL) - DuckDB")
    logger.info("=======================================================================")

    db_manager = DatabaseManager(in_memory=True)
    con = db_manager.connect()

    extractor = Extractor(con)
    transformer = Transformer(con)
    analyzer = Analyzer(con)

    try:
        # 1. Extrakce
        if not extractor.extract_sources():
            logger.error("Extrakce selhala. Ukončuji program.")
            sys.exit(1)

        # 2. Transformace (DDL, Čištění dat)
        transformer.create_target_schema()
        transformer.transform_and_clean_data()

        # 3. Analytika a Load
        analyzer.run_all_analytics() # Spuštění všech 3 reportů
        analyzer.export_database_to_csv()

        logger.info("[✓] CELÝ ETL PROCES ÚSPĚŠNĚ DOBĚHL Aplikace končí.")

    except Exception as e:
        logger.critical(f"[!] Nastala neočekávaná systémová chyba: {e}")
        
    finally:
        db_manager.close()

if __name__ == "__main__":
    main()