import re


class TextNormalizationService:
    ILLEGAL_CHARACTERS_RE = re.compile(r"[\x00-\x08\x0B-\x0C\x0E-\x1F]")

    INLINE_FOOTER_RE = re.compile(
        r"Termo de Referência\s+\d+\s+SEI\s+[\d\.\-\/]+\s*\/\s*pg\.\s*\d+",
        flags=re.IGNORECASE,
    )

    FIRST_PAGE_HEADER_PATTERNS = [
        re.compile(r"^POLÍCIA CIENTÍFICA DO RIO GRANDE DO NORTE$", re.IGNORECASE),
        re.compile(r"^Rua dos Campos,.*$", re.IGNORECASE),
        re.compile(r"^Telefone:.*$", re.IGNORECASE),
        re.compile(r"^TERMO DE REFERÊNCIA$", re.IGNORECASE),
        re.compile(r"^Processo nº .*?$", re.IGNORECASE),
    ]

    GENERIC_NOISE_LINE_PATTERNS = [
        re.compile(r"^Termo de Referência\s+\d+\s+SEI\s+[\d\.\-\/]+\s*\/\s*pg\.\s*\d+$", re.IGNORECASE),
        re.compile(r"^TERMO DESCRIÇÃO$", re.IGNORECASE),
        re.compile(r"^Item Descrição \(sucinta\)$", re.IGNORECASE),
        re.compile(r"^Unidade$", re.IGNORECASE),
        re.compile(r"^de$", re.IGNORECASE),
        re.compile(r"^Medida$", re.IGNORECASE),
        re.compile(r"^Catser$", re.IGNORECASE),
        re.compile(r"^Quantidade$", re.IGNORECASE),
        re.compile(r"^/ mês$", re.IGNORECASE),
        re.compile(r"^anual$", re.IGNORECASE),
        re.compile(r"^total$", re.IGNORECASE),
    ]

    NUMERIC_ONLY_TABLE_ROW_RE = re.compile(r"^(?:\d+\s+){3,}\d+$")

    TOPIC_START_PATTERNS = [
        re.compile(r"^(?:\d{1,3}\.){4}\s*\S"),   # 6.15.1.1.
        re.compile(r"^(?:\d{1,3}\.){3}\s*\S"),   # 6.15.1.
        re.compile(r"^(?:\d{1,3}\.){2}\s*\S"),   # 6.15.
        re.compile(r"^(?:\d{1,3}\.){1}\s*\S"),   # 6.
        re.compile(r"^[a-z][\)\.]\s*\S", re.IGNORECASE),  # a) / a.
        re.compile(r"^[IVXLCDM]+[\)\.\-]\s*\S", re.IGNORECASE),  # I- / I. / I)
        re.compile(r"^ITEM\s+\d+\b", re.IGNORECASE),
    ]

    LABEL_ONLY_PATTERNS = [
        re.compile(r"^(?:\d{1,3}\.){4}$"),
        re.compile(r"^(?:\d{1,3}\.){3}$"),
        re.compile(r"^(?:\d{1,3}\.){2}$"),
        re.compile(r"^(?:\d{1,3}\.){1}$"),
        re.compile(r"^[a-z][\)\.]$", re.IGNORECASE),
        re.compile(r"^[IVXLCDM]+[\)\.\-]$", re.IGNORECASE),
        re.compile(r"^ITEM\s+\d+$", re.IGNORECASE),
    ]

    SPLIT_PATTERNS = [
        re.compile(r"^((?:\d{1,3}\.){4})\s*(.*)$"),
        re.compile(r"^((?:\d{1,3}\.){3})\s*(.*)$"),
        re.compile(r"^((?:\d{1,3}\.){2})\s*(.*)$"),
        re.compile(r"^((?:\d{1,3}\.){1})\s*(.*)$"),
        re.compile(r"^([a-z][\)\.])\s*(.*)$", re.IGNORECASE),
        re.compile(r"^([IVXLCDM]+[\)\.\-])\s*(.*)$", re.IGNORECASE),
        re.compile(r"^(ITEM\s+\d+)\s*(.*)$", re.IGNORECASE),
    ]

    INLINE_TOPIC_PATTERNS = [
        re.compile(
            r"(?<=[A-Za-zÀ-ÿ\)])\.\s*(?=((?:\d{1,3}\.){1,4}\s+[A-ZÁÉÍÓÚÂÊÔÃÕÇ]))"
        ),
        re.compile(
            r"(?<=[A-Za-zÀ-ÿ\)]):\s*(?=([a-z][\)\.]\s+[A-ZÁÉÍÓÚÂÊÔÃÕÇa-záéíóúâêôãõç]))",
            re.IGNORECASE
        ),
        re.compile(
            r"(?<=[A-Za-zÀ-ÿ\)])\.\s*(?=(ITEM\s+\d+\b))",
            re.IGNORECASE
        ),
    ]

    GLOSSARY_ROW_RE = re.compile(r"^[A-ZÇ]{2,8}\s+.+$")

    def normalize(self, pages: list[dict]) -> list[dict]:
        normalized_segments = []

        for page in pages:
            page_number = page["pagina"]
            raw_text = page["texto"]

            text = self._sanitize_text(raw_text)
            raw_lines = self._split_raw_lines(text)
            raw_lines = self._filter_noise_lines(raw_lines, page_number)

            logical_lines = self._build_logical_lines(raw_lines)
            expanded_lines = self._expand_inline_topics(logical_lines)

            for line in expanded_lines:
                segment = self._build_segment(page_number, line)

                if self._should_keep_segment(segment):
                    normalized_segments.append(segment)

        return normalized_segments

    def _sanitize_text(self, text: str) -> str:
        if not text:
            return ""

        text = text.replace("\r\n", "\n").replace("\r", "\n")
        text = self.ILLEGAL_CHARACTERS_RE.sub("", text)

        text = text.replace("\xa0", " ")
        text = text.replace("“", '"').replace("”", '"')
        text = text.replace("‘", "'").replace("’", "'")
        text = text.replace("–", "-").replace("—", "-")

        text = self.INLINE_FOOTER_RE.sub("\n", text)
        text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)

        return text

    def _split_raw_lines(self, text: str) -> list[str]:
        lines = []

        for raw_line in text.splitlines():
            line = re.sub(r"\s+", " ", raw_line).strip()

            if not line:
                continue

            line = self._normalize_marker_spacing(line)
            line = self._repair_numeric_artifacts(line)
            lines.append(line)

        return lines

    def _repair_numeric_artifacts(self, line: str) -> str:
        # 32. 449 -> 32.449
        line = re.sub(r"(?<=\d)\.\s+(?=\d{3}\b)", ".", line)

        # 8.300. 000 -> 8.300.000
        line = re.sub(r"(?<=\d)\.\s+(?=\d{3}\b)", ".", line)

        # (1: N) ou (1: N -> (1:N)
        line = re.sub(r"\(\s*(\d+)\s*:\s*([A-Za-z])\s*\)", r"(\1:\2)", line)

        # 1: N -> 1:N
        line = re.sub(r"(?<=\d)\s*:\s*(?=[A-Za-z]\b)", ":", line)

        return line

    def _normalize_marker_spacing(self, line: str) -> str:
        line = re.sub(r"^((?:\d{1,3}\.){1,4})(?=\S)", r"\1 ", line)
        line = re.sub(r"^([a-z][\)\.])(?=\S)", r"\1 ", line, flags=re.IGNORECASE)
        line = re.sub(r"^(ITEM\s+\d+)(?=\S)", r"\1 ", line, flags=re.IGNORECASE)
        return line.strip()

    def _filter_noise_lines(self, lines: list[str], page_number: int) -> list[str]:
        filtered = []

        for line in lines:
            if page_number == 1 and self._matches_any(line, self.FIRST_PAGE_HEADER_PATTERNS):
                continue

            if self._matches_any(line, self.GENERIC_NOISE_LINE_PATTERNS):
                continue

            if self._is_probable_numeric_table_row(line):
                continue

            filtered.append(line)

        return filtered

    def _is_probable_numeric_table_row(self, line: str) -> bool:
        return bool(self.NUMERIC_ONLY_TABLE_ROW_RE.match(line))

    def _build_logical_lines(self, raw_lines: list[str]) -> list[str]:
        logical_lines = []
        buffer = ""

        for line in raw_lines:
            if self._is_label_only_line(line):
                if buffer:
                    logical_lines.append(buffer.strip())
                buffer = line
                continue

            if self._is_topic_line(line):
                if buffer:
                    logical_lines.append(buffer.strip())
                buffer = line
                continue

            if self._is_glossary_like_row(line):
                if buffer:
                    logical_lines.append(buffer.strip())
                buffer = line
                continue

            if not buffer:
                buffer = line
            else:
                buffer = f"{buffer} {line}"

        if buffer:
            logical_lines.append(buffer.strip())

        return logical_lines

    def _expand_inline_topics(self, logical_lines: list[str]) -> list[str]:
        expanded = []

        for line in logical_lines:
            line = self._insert_inline_splits(line)
            parts = [part.strip() for part in line.split("|||") if part.strip()]
            expanded.extend(parts)

        return expanded

    def _insert_inline_splits(self, line: str) -> str:
        for pattern in self.INLINE_TOPIC_PATTERNS:
            line = pattern.sub(" ||| ", line)

        return re.sub(r"\s+", " ", line).strip()

    def _is_topic_line(self, line: str) -> bool:
        return self._matches_any(line, self.TOPIC_START_PATTERNS)

    def _is_label_only_line(self, line: str) -> bool:
        return self._matches_any(line, self.LABEL_ONLY_PATTERNS)

    def _is_glossary_like_row(self, line: str) -> bool:
        match = self.GLOSSARY_ROW_RE.match(line)

        if not match:
            return False

        first_token = line.split(" ", 1)[0]
        remainder = line[len(first_token):].strip()

        if remainder.isupper():
            return False

        if not any(char.islower() for char in remainder):
            return False

        return True

    def _build_segment(self, page_number: int, line: str) -> dict:
        label, content = self._split_label_and_content(line)
        merged_content = self._merge_label_and_content(label, content)

        return {
            "pagina": page_number,
            "conteudo": merged_content,
        }

    def _split_label_and_content(self, line: str) -> tuple[str | None, str]:
        for pattern in self.SPLIT_PATTERNS:
            match = pattern.match(line)

            if match:
                label = match.group(1).strip()
                content = match.group(2).strip()
                return label, content

        return None, line.strip()

    def _merge_label_and_content(self, label: str | None, content: str) -> str:
        content = re.sub(r"\s+", " ", content).strip()

        if label and content:
            return f"{label} {content}"

        if label and not content:
            return label.strip()

        return content

    def _should_keep_segment(self, segment: dict) -> bool:
        content = segment["conteudo"].strip()

        if not content:
            return False

        orphan_marker_patterns = [
            r"^(?:\d{1,3}\.){1,4}$",
            r"^[a-z][\)\.]$",
            r"^[IVXLCDM]+[\)\.\-]$",
            r"^ITEM\s+\d+$",
        ]

        for pattern in orphan_marker_patterns:
            if re.fullmatch(pattern, content, flags=re.IGNORECASE):
                return False

        return True

    def _matches_any(self, line: str, patterns: list[re.Pattern]) -> bool:
        return any(pattern.match(line) for pattern in patterns)