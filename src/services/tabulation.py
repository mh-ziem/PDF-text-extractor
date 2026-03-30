class TabulationService:
    def tabulate(self, normalized_segments: list[dict]) -> list[dict]:
        rows = []

        for index, segment in enumerate(normalized_segments, start=1):
            rows.append({
                "ordem": index,
                "pagina": segment["pagina"],
                "conteudo": segment["conteudo"],
                "observacao": "",
            })

        return rows