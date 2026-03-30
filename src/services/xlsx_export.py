from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter


class XlsxExportService:
    def export(self, rows: list[dict], output_file: str) -> str:
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Edital"

        headers = ["ordem", "pagina", "conteudo", "observacao"]
        sheet.append(headers)

        for row in rows:
            sheet.append([
                row["ordem"],
                row["pagina"],
                row["conteudo"],
                row["observacao"],
            ])
        self._format_header(sheet)
        self._format_sheet(sheet)
        self._adjust_column_widths(sheet)

        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        workbook.save(output_path)
        return str(output_path)

    def _format_header(self, sheet) -> None:
        header_fill = PatternFill(fill_type="solid", fgColor="1F4E78")
        header_font = Font(color="FFFFFF", bold=True)

        for cell in sheet[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")

    def _format_sheet(self, sheet) -> None:
        sheet.freeze_panes = "A2"

        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(vertical="top", wrap_text=True)

        sheet.column_dimensions["A"].width = 10
        sheet.column_dimensions["B"].width = 10
        sheet.column_dimensions["C"].width = 15
        sheet.column_dimensions["D"].width = 100
        sheet.column_dimensions["E"].width = 40

    def _adjust_column_widths(self, sheet) -> None:
        for column_cells in sheet.columns:
            column_letter = get_column_letter(column_cells[0].column)

            if column_letter in ["D", "E"]:
                continue

            max_length = 0
            for cell in column_cells:
                cell_value = "" if cell.value is None else str(cell.value)
                if len(cell_value) > max_length:
                    max_length = len(cell_value)

            adjusted_width = min(max_length + 2, 30)
            sheet.column_dimensions[column_letter].width = adjusted_width