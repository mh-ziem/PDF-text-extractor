from src.services.extractor import PDFExtractionService
from src.services.normalize import TextNormalizationService
from src.services.tabulation import TabulationService
from src.services.xlsx_export import XlsxExportService


def build_pages(document):
    return [
        {
            "pagina": page.page_number,
            "texto": page.text
        }
        for page in document.pages
        if page.text and page.text.strip()
    ]


def preview_normalized_segments(segments, limit=10):
    print("\n" + "=" * 80)
    print("RESULTADO DA NORMALIZAÇÃO")
    print("=" * 80)
    print(f"Total de segmentos normalizados: {len(segments)}")
    print("=" * 80)

    for index, segment in enumerate(segments[:limit], start=1):
        print(f"Segmento {index}")
        print(f"Página: {segment['pagina']}")
        print(f"Conteúdo: {segment['conteudo']}")
        print("-" * 80)


def preview_tabulated_rows(rows, limit=10):
    print("\n" + "=" * 80)
    print("RESULTADO DA TABULAÇÃO")
    print("=" * 80)
    print(f"Total de linhas tabuladas: {len(rows)}")
    print("=" * 80)

    for index, row in enumerate(rows[:limit], start=1):
        print(f"Linha {index}")
        print(f"Ordem: {row['ordem']}")
        print(f"Página: {row['pagina']}")
        print(f"Conteúdo: {row['conteudo']}")
        print(f"Observação: {row['observacao']}")
        print("-" * 80)


def main():
    pdf_path = "/mnt/c/sandbox_codes/textExtractor/data/edital.pdf"
    output_file = "/mnt/c/sandbox_codes/textExtractor/output/edital_extraido.xlsx"

    extractor = PDFExtractionService(log_every=5)
    normalizer = TextNormalizationService()
    tabulator = TabulationService()
    exporter = XlsxExportService()

    print("\nIniciando extração...")
    document = extractor.extract_document(pdf_path)

    print("\nMontando páginas...")
    pages = build_pages(document)

    print("\nIniciando normalização...")
    normalized_segments = normalizer.normalize(pages)
    preview_normalized_segments(normalized_segments, limit=15)

    print("\nIniciando tabulação...")
    tabulated_rows = tabulator.tabulate(normalized_segments)
    preview_tabulated_rows(tabulated_rows, limit=15)

    print("\nExportando para XLSX...")
    exported_file = exporter.export(tabulated_rows, output_file)

    print("\n" + "=" * 80)
    print("PROCESSO FINALIZADO")
    print("=" * 80)
    print(f"Arquivo exportado: {exported_file}")
    print(f"Total de páginas processadas: {len(pages)}")
    print(f"Total de segmentos normalizados: {len(normalized_segments)}")
    print(f"Total de linhas exportadas: {len(tabulated_rows)}")
    print("=" * 80)


if __name__ == "__main__":
    main()