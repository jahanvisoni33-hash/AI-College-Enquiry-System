"""Build a non-destructive import script from the supplied MySQL dump.

This keeps the original table definitions and sample information, changes table
creation to CREATE IF NOT EXISTS and makes seed inserts skip duplicate rows.
The dump's sample admin login is intentionally omitted because it is plaintext.
"""

from pathlib import Path
import re


HERE = Path(__file__).resolve().parent
source = (HERE / "college_enquiry.sql").read_text(encoding="utf-8")
source = re.sub(r"(?m)^DROP TABLE IF EXISTS `[^`]+`;\r?\n", "", source)
source = re.sub(r"(?m)^INSERT INTO `admins`.*;\r?\n", "", source)
source = re.sub(r"(?m)^INSERT INTO `", "INSERT IGNORE INTO `", source)
source = re.sub(r"(?m)^LOCK TABLES `[^`]+` WRITE;\r?\n", "", source)
source = re.sub(r"(?m)^UNLOCK TABLES;\r?\n", "", source)
source = re.sub(r"(?m)^/\*!40000 ALTER TABLE `[^`]+` (?:DISABLE|ENABLE) KEYS \*/;\r?\n", "", source)
source = source.replace("CREATE TABLE `", "CREATE TABLE IF NOT EXISTS `")
(HERE / "college_enquiry_safe_import.sql").write_text(source, encoding="utf-8")
print("Created database/college_enquiry_safe_import.sql")
