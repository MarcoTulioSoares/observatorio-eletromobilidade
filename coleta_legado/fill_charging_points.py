import csv
import math
import os
import shutil
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict


WORKBOOK_PATH = os.path.join(os.getcwd(), "Licenciamento_Veiculos_Brasil_2006_2026.xlsx")
OBSERVED_CSV_PATH = os.path.join(os.getcwd(), "docs", "recarga_uf_fev2026_observado.csv")
OUTPUT_CSV_PATH = os.path.join(os.getcwd(), "docs", "pontos_recarga_publicos_semipublicos_uf_ano.csv")

NS_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_PKG = "http://schemas.openxmlformats.org/package/2006/relationships"
NS = {"a": NS_MAIN, "pr": NS_PKG}

NATIONAL_TOTALS = {
    2021: 800,
    2022: 2862,
    2023: 4300,
    2024: 12137,
    2025: 16880,
    2026: 21061,
}

COLUMN_CODE = "Pontos_Recarga_Publicos_Semipublicos_UF"
COLUMN_LABEL = "Pontos_Recarga_Publicos_Semipublicos_UF"


def col_ref_to_index(cell_ref):
    letters = []
    for ch in cell_ref:
        if ch.isalpha():
            letters.append(ch.upper())
        else:
            break
    idx = 0
    for ch in letters:
        idx = idx * 26 + (ord(ch) - 64)
    return idx - 1


def index_to_col_ref(index):
    n = index + 1
    chars = []
    while n > 0:
        n, rem = divmod(n - 1, 26)
        chars.append(chr(65 + rem))
    return "".join(reversed(chars))


def parse_numeric(value):
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def load_shared_strings(archive):
    shared = []
    if "xl/sharedStrings.xml" not in archive.namelist():
        return shared
    root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
    for si in root.findall("a:si", NS):
        shared.append("".join(t.text or "" for t in si.findall(".//a:t", NS)))
    return shared


def load_sheet_rows(sheet_name):
    with zipfile.ZipFile(WORKBOOK_PATH) as archive:
        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        rels = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        rel_map = {rel.attrib["Id"]: rel.attrib["Target"] for rel in rels.findall("pr:Relationship", NS)}
        target = None
        for sheet in workbook.findall("a:sheets/a:sheet", NS):
            if sheet.attrib["name"] == sheet_name:
                rid = sheet.attrib["{" + NS_REL + "}id"]
                rel_target = rel_map[rid]
                if rel_target.startswith("/"):
                    target = rel_target.lstrip("/")
                else:
                    target = os.path.normpath(os.path.join("xl", rel_target)).replace("\\", "/")
                break
        if target is None:
            raise RuntimeError(f"Sheet {sheet_name} not found.")

        shared = load_shared_strings(archive)
        root = ET.fromstring(archive.read(target))

    rows = {}
    max_col = 0
    for row in root.findall("a:sheetData/a:row", NS):
        row_index = int(row.attrib["r"])
        values = {}
        for cell in row.findall("a:c", NS):
            col_index = col_ref_to_index(cell.attrib.get("r", "A1"))
            max_col = max(max_col, col_index)
            cell_type = cell.attrib.get("t")
            value_node = cell.find("a:v", NS)
            value = None if value_node is None else value_node.text
            if cell_type == "s" and value is not None:
                value = shared[int(value)]
            elif cell_type == "inlineStr":
                inline_node = cell.find("a:is", NS)
                value = "".join(node.text or "" for node in inline_node.findall(".//a:t", NS)) if inline_node is not None else None
            values[col_index] = value
        rows[row_index] = values

    dense_rows = []
    for row_index in sorted(rows):
        current = [None] * (max_col + 1)
        for col_index, value in rows[row_index].items():
            current[col_index] = value
        dense_rows.append(current)
    return dense_rows


def load_panel_rows():
    rows = load_sheet_rows("Plan1")
    header_codes = [str(value).strip() if value is not None else "" for value in rows[0]]
    data_rows = rows[2:]
    panel = []
    for raw in data_rows:
        row = {}
        for idx, code in enumerate(header_codes):
            if not code:
                continue
            row[code] = raw[idx] if idx < len(raw) else None
        state = row.get("Sigla") or row.get("Estado")
        year = parse_numeric(row.get("Ano"))
        ae = parse_numeric(row.get("AE"))
        te = parse_numeric(row.get("TE"))
        cle = parse_numeric(row.get("CLE"))
        be = parse_numeric(row.get("BE"))
        vet = parse_numeric(row.get("VET"))
        if vet is None:
            components = [value for value in (ae, te, cle, be) if value is not None]
            vet = sum(components) if components else 0.0
        if state is None or year is None:
            continue
        panel.append({"state": str(state).strip(), "year": int(year), "vet": vet or 0.0})
    return panel


def load_observed_2026():
    observed = {}
    with open(OBSERVED_CSV_PATH, encoding="utf-8") as handle:
        reader = csv.DictReader(handle, delimiter=";")
        for row in reader:
            total = parse_numeric(row["TOTAL"])
            if total is None:
                total = (parse_numeric(row["AC"]) or 0.0) + (parse_numeric(row["DC"]) or 0.0)
            observed[row["UF"].strip()] = int(round(total))
    return observed


def allocate_integer(total, weights):
    positive = {key: max(value, 0.0) for key, value in weights.items()}
    weight_sum = sum(positive.values())
    if total <= 0 or weight_sum <= 0:
        return {key: 0 for key in positive}

    raw = {key: (positive[key] / weight_sum) * total for key in positive}
    base = {key: int(math.floor(value)) for key, value in raw.items()}
    remainder = total - sum(base.values())
    ranked = sorted(((raw[key] - base[key], key) for key in raw), reverse=True)
    for _, key in ranked[:remainder]:
        base[key] += 1
    return base


def build_series(panel_rows, observed_2026):
    states = sorted({row["state"] for row in panel_rows})
    cumulative = defaultdict(float)
    series = {}

    panel_rows = sorted(panel_rows, key=lambda item: (item["year"], item["state"]))
    by_year_state = {(row["state"], row["year"]): row["vet"] for row in panel_rows}

    for year in sorted({row["year"] for row in panel_rows}):
        for state in states:
            cumulative[state] += by_year_state.get((state, year), 0.0)
        if year in NATIONAL_TOTALS and year < 2026:
            allocated = allocate_integer(NATIONAL_TOTALS[year], cumulative)
            for state, value in allocated.items():
                series[(state, year)] = value

    for state, value in observed_2026.items():
        series[(state, 2026)] = value
    return series


def write_output_csv(series):
    os.makedirs(os.path.dirname(OUTPUT_CSV_PATH), exist_ok=True)
    with open(OUTPUT_CSV_PATH, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter=";")
        writer.writerow(["UF", "ANO", "PONTOS_RECARGA", "FONTE_METODO"])
        for (state, year), value in sorted(series.items(), key=lambda item: (item[0][1], item[0][0])):
            if year == 2026:
                method = "observado_ABVE_Tupi_fev2026"
            else:
                method = "proxy_cota_cumulativa_VET_sobre_total_nacional_validado"
            writer.writerow([state, year, value, method])


def ensure_inline_string_cell(row_element, column_index, row_number, text):
    cell_ref = f"{index_to_col_ref(column_index)}{row_number}"
    target = None
    insert_at = None
    for pos, cell in enumerate(list(row_element)):
        current_col = col_ref_to_index(cell.attrib.get("r", cell_ref))
        if current_col == column_index:
            target = cell
            break
        if current_col > column_index and insert_at is None:
            insert_at = pos
    if target is None:
        target = ET.Element(f"{{{NS_MAIN}}}c", {"r": cell_ref})
        if insert_at is None:
            row_element.append(target)
        else:
            row_element.insert(insert_at, target)
    target.attrib["t"] = "inlineStr"
    for child in list(target):
        target.remove(child)
    is_node = ET.SubElement(target, f"{{{NS_MAIN}}}is")
    t_node = ET.SubElement(is_node, f"{{{NS_MAIN}}}t")
    t_node.text = text


def ensure_numeric_cell(row_element, column_index, row_number, value):
    cell_ref = f"{index_to_col_ref(column_index)}{row_number}"
    target = None
    insert_at = None
    for pos, cell in enumerate(list(row_element)):
        current_col = col_ref_to_index(cell.attrib.get("r", cell_ref))
        if current_col == column_index:
            target = cell
            break
        if current_col > column_index and insert_at is None:
            insert_at = pos
    if target is None:
        target = ET.Element(f"{{{NS_MAIN}}}c", {"r": cell_ref})
        if insert_at is None:
            row_element.append(target)
        else:
            row_element.insert(insert_at, target)
    target.attrib.pop("t", None)
    for child in list(target):
        target.remove(child)
    value_node = ET.SubElement(target, f"{{{NS_MAIN}}}v")
    value_node.text = str(int(value))


def clear_cell(row_element, column_index):
    target = None
    for cell in list(row_element):
        current_col = col_ref_to_index(cell.attrib.get("r", "A1"))
        if current_col == column_index:
            target = cell
            break
    if target is not None:
        row_element.remove(target)


def cell_to_text(cell, shared_strings):
    cell_type = cell.attrib.get("t")
    value_node = cell.find("a:v", NS)
    value = None if value_node is None else value_node.text
    if cell_type == "s" and value is not None:
        return shared_strings[int(value)]
    if cell_type == "inlineStr":
        inline_node = cell.find("a:is", NS)
        if inline_node is not None:
            return "".join(node.text or "" for node in inline_node.findall(".//a:t", NS))
    return value


def update_workbook(series):
    temp_dir = tempfile.mkdtemp(prefix="tcc_recarga_")
    try:
        with zipfile.ZipFile(WORKBOOK_PATH) as archive:
            archive.extractall(temp_dir)

        workbook_xml = os.path.join(temp_dir, "xl", "workbook.xml")
        rels_xml = os.path.join(temp_dir, "xl", "_rels", "workbook.xml.rels")
        wb = ET.parse(workbook_xml).getroot()
        rels = ET.parse(rels_xml).getroot()
        rel_map = {rel.attrib["Id"]: rel.attrib["Target"] for rel in rels.findall("pr:Relationship", NS)}

        shared_strings = []
        shared_path = os.path.join(temp_dir, "xl", "sharedStrings.xml")
        if os.path.exists(shared_path):
            shared_root = ET.parse(shared_path).getroot()
            for si in shared_root.findall("a:si", NS):
                shared_strings.append("".join(t.text or "" for t in si.findall(".//a:t", NS)))

        for sheet in wb.findall("a:sheets/a:sheet", NS):
            name = sheet.attrib["name"]
            if name not in ("Plan1", "Planilha1"):
                continue
            rid = sheet.attrib["{" + NS_REL + "}id"]
            rel_target = rel_map[rid]
            if rel_target.startswith("/"):
                relative_target = rel_target.lstrip("/").replace("/", os.sep)
            else:
                relative_target = os.path.normpath(os.path.join("xl", rel_target.replace("/", os.sep)))
            path = os.path.join(temp_dir, relative_target)

            tree = ET.parse(path)
            root = tree.getroot()
            rows = root.findall("a:sheetData/a:row", NS)
            header_row = rows[0]
            label_row = rows[1]

            header_map = {}
            max_col = 0
            for cell in header_row.findall("a:c", NS):
                col_index = col_ref_to_index(cell.attrib.get("r", "A1"))
                max_col = max(max_col, col_index)
                header_map[col_index] = cell_to_text(cell, shared_strings)

            existing_index = next((idx for idx, value in header_map.items() if value == COLUMN_CODE), None)
            if existing_index is None:
                fuel_col = next(idx for idx, value in header_map.items() if value == "Preco_Comb_GLP")
                target_col = fuel_col + 1
                ensure_inline_string_cell(header_row, target_col, 1, COLUMN_CODE)
                ensure_inline_string_cell(label_row, target_col, 2, COLUMN_LABEL)
            else:
                target_col = existing_index

            # refresh header map after potential insertion
            header_map = {}
            for cell in header_row.findall("a:c", NS):
                col_index = col_ref_to_index(cell.attrib.get("r", "A1"))
                header_map[col_index] = cell_to_text(cell, shared_strings)

            sigla_col = next(idx for idx, value in header_map.items() if value == "Sigla")
            year_col = next(idx for idx, value in header_map.items() if str(value).strip() == "Ano")

            for row in rows[2:]:
                row_number = int(row.attrib["r"])
                cell_map = {col_ref_to_index(cell.attrib.get("r", "A1")): cell for cell in row.findall("a:c", NS)}
                sigla_cell = cell_map.get(sigla_col)
                year_cell = cell_map.get(year_col)
                if sigla_cell is None or year_cell is None:
                    continue
                state = cell_to_text(sigla_cell, shared_strings)
                year_text = cell_to_text(year_cell, shared_strings)
                year = int(float(year_text)) if year_text is not None else None
                if state is None or year is None:
                    continue
                value = series.get((str(state).strip(), year))
                if value is not None:
                    ensure_numeric_cell(row, target_col, row_number, value)
                else:
                    clear_cell(row, target_col)

            tree.write(path, encoding="utf-8", xml_declaration=True)

        temp_output = WORKBOOK_PATH + ".tmp"
        if os.path.exists(temp_output):
            os.remove(temp_output)
        with zipfile.ZipFile(temp_output, "w", compression=zipfile.ZIP_DEFLATED) as out:
            for folder, _, files in os.walk(temp_dir):
                for file_name in files:
                    full_path = os.path.join(folder, file_name)
                    arc_name = os.path.relpath(full_path, temp_dir).replace("\\", "/")
                    out.write(full_path, arc_name)
        os.replace(temp_output, WORKBOOK_PATH)
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def main():
    panel_rows = load_panel_rows()
    observed_2026 = load_observed_2026()
    series = build_series(panel_rows, observed_2026)
    write_output_csv(series)
    update_workbook(series)
    print(f"Wrote series to {OUTPUT_CSV_PATH}")


if __name__ == "__main__":
    main()
