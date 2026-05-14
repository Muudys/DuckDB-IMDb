import os
import logging

# Nastavení cest k datovým souborům
DATA_DIR = "data"
EXPORT_DIR = "export"

# Zdrojové soubory IMDb (Rozbalené .tsv soubory)
SOURCE_FILES = {
    'raw_titles': 'title.basics.tsv',
    'raw_names': 'name.basics.tsv',
    'raw_principals': 'title.principals.tsv',
    'raw_ratings': 'title.ratings.tsv'
}

# Nastavení logování pro profesionální výstup
def setup_logger() -> logging.Logger:
    """Nastaví a vrátí logger pro celý projekt."""
    # Vytvoření složky pro exporty a logy, pokud neexistuje
    if not os.path.exists(EXPORT_DIR):
        os.makedirs(EXPORT_DIR)

    logger = logging.getLogger("PDBS_Project")
    logger.setLevel(logging.DEBUG)

    # Formátování logovacích zpráv
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - [%(module)s] - %(message)s')

    # Výpis do konzole
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(formatter)
    logger.addHandler(ch)

    # Výpis do souboru
    fh = logging.FileHandler(os.path.join(EXPORT_DIR, "etl_pipeline.log"), mode='w', encoding='utf-8')
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(formatter)
    logger.addHandler(fh)

    return logger

# Vytvoření globálního loggeru
logger = setup_logger()