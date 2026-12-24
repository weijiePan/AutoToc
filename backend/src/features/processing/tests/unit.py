from difflib import SequenceMatcher
import re
import unittest
import pandas as pd

# ==========================================
# Implementations Under Test
# ==========================================

# 1. Title Cleaning Regexes
DOTS_RE = re.compile(r'(?:\.\s*){2,}')

def clean_up_title(title: str) -> str:
    """Strips dot leaders and collapses extra spaces without deleting words."""
    cleaned = DOTS_RE.sub(" ", title)
    return re.sub(r"\s+", " ", cleaned).strip()

def strip_ocr_hallucinations(text: str) -> str:
    """Removes hallucinated tokens with 3+ repeated characters (e.g. eeeeeee, .....)."""
    text = re.sub(r"\b([a-zA-Z0-9\.\-])\1{2,}\b", "", text)
    return re.sub(r"\s+", " ", text).strip()

# 2. Line Reconstruction & Clustering Logic
def compute_y_center(top: float, height: float) -> float:
    return top + (height / 2.0)

def compute_dynamic_y_tolerance(heights: list[float]) -> float:
    if not heights:
        return 12.0
    sorted_h = sorted(heights)
    median_h = sorted_h[len(sorted_h) // 2]
    return max(6.0, float(median_h) * 0.45)

def cluster_words_into_lines(df: pd.DataFrame, custom_y_tolerance: float = None) -> list[str]:
    """Clusters words into horizontal lines using y_center midpoints and confidence filtering."""
    # Filter confidence >= 50
    valid_df = df[(df["conf"] == -1) | (df["conf"] >= 50)].copy()
    valid_df = valid_df[valid_df["text"].notna() & (valid_df["text"].astype(str).str.strip() != "")].copy()

    if valid_df.empty:
        return []

    valid_df["y_center"] = valid_df.apply(lambda r: compute_y_center(r["top"], r["height"]), axis=1)

    if custom_y_tolerance is None:
        y_tolerance = compute_dynamic_y_tolerance(valid_df["height"].tolist())
    else:
        y_tolerance = custom_y_tolerance

    # Sequential line assignment with running y_center baseline
    lines_words = []
    line_ys = []

    for _, row in valid_df.sort_values("y_center").iterrows():
        yc = row["y_center"]

        matched_idx = None
        for idx, ly in enumerate(line_ys):
            if abs(yc - ly) <= y_tolerance:
                matched_idx = idx
                break

        if matched_idx is not None:
            lines_words[matched_idx].append(row)
            count = len(lines_words[matched_idx])
            line_ys[matched_idx] = ((line_ys[matched_idx] * (count - 1)) + yc) / count
        else:
            lines_words.append([row])
            line_ys.append(yc)

    # Sort each line left-to-right
    result_lines = []
    for line_list in lines_words:
        sorted_words = sorted(line_list, key=lambda r: r["left"])
        line_str = " ".join([str(r["text"]).strip() for r in sorted_words])
        result_lines.append(line_str)

    return result_lines

# 3. Fuzzy Similarity & Multi-line Window Matching
def partial_similarity(title: str, page_text: str) -> float:
    """Finds best fuzzy similarity ratio of title inside page_text."""
    clean_title = re.sub(r"\s+", " ", title.lower()).strip()
    clean_page = re.sub(r"\s+", " ", page_text.lower()).strip()

    if not clean_title or not clean_page:
        return 0.0

    if clean_title in clean_page:
        return 1.0

    matcher = SequenceMatcher(None, clean_title, clean_page)
    match = matcher.find_longest_match(0, len(clean_title), 0, len(clean_page))
    if match.size == 0:
        return 0.0

    start_idx = max(0, match.b - match.a)
    end_idx = min(len(clean_page), start_idx + len(clean_title) + 5)
    snippet = clean_page[start_idx:end_idx]

    return SequenceMatcher(None, clean_title, snippet).ratio()

def find_multiline_heading_on_page(page_lines: list[str], target_title: str, threshold: float = 0.75) -> bool:
    """Checks single lines and 2/3-line sliding windows for target heading."""
    clean_target = re.sub(r"[^\w\s]", "", target_title.lower()).strip()
    candidates = []
    n = len(page_lines)
    for i in range(n):
        candidates.append(page_lines[i])
        if i + 1 < n:
            candidates.append(f"{page_lines[i]} {page_lines[i+1]}")
        if i + 2 < n:
            candidates.append(f"{page_lines[i]} {page_lines[i+1]} {page_lines[i+2]}")

    for cand in candidates:
        clean_cand = re.sub(r"[^\w\s]", "", cand.lower()).strip()
        if not clean_cand:
            continue
        if SequenceMatcher(None, clean_target, clean_cand).ratio() >= threshold:
            return True
    return False

# 4. Page Offset Compensator
def main_page_compensate_constant(
    mock_pages: list[str],
    mapping: tuple[str, int],
    toc_end: int,
    compensator_discovery_limit: int = 30,
    similarity_threshold: float = 0.75,
) -> int | None:
    if toc_end is None:
        raise ValueError("toc not given")

    start = toc_end + 1
    if start >= len(mock_pages):
        raise ValueError("insufficient page count")

    end = min(start + compensator_discovery_limit, len(mock_pages))
    target_title, printed_page = mapping

    for i in range(start, end):
        txt = re.sub(r"\s+", " ", mock_pages[i])
        if partial_similarity(target_title, txt) >= similarity_threshold:
            return i - printed_page

    return None

# 5. Region Detection & Filtering
def is_toc_by_regex(lines: list[str], tolerance: float = 0.6, min_lines: int = 4, min_candidates: int = 3) -> bool:
    if not lines or len(lines) < min_lines:
        return False

    possible = sum(1 for line in lines if re.search(r"\d+$", line.strip()))
    if possible < min_candidates:
        return False
    return (possible / len(lines)) > tolerance

def get_toc_region_robust(toc_candidates: list[int], max_gap: int = 1) -> tuple[int, int] | None:
    if not toc_candidates:
        return None

    sorted_c = sorted(list(set(toc_candidates)))
    clusters = []
    current = [sorted_c]

    for i in range(1, len(sorted_c)):
        if sorted_c[i] - sorted_c[i - 1] <= (max_gap + 1):
            current.append(sorted_c[i])
        else:
            clusters.append(current)
            current = [sorted_c[i]]
    clusters.append(current)

    best = max(clusters, key=len)
    if len(best) == 1 and len(sorted_c) > 1:
        return None
    return (best, best[-1])

# ==========================================
# Test Suite
# ==========================================

class TestTitleCleaning(unittest.TestCase):

    def test_dots_regex_preserves_valid_words(self):
        """Verify DOTS_RE does NOT erase words like 'Introduction'."""
        text = "1.1 Introduction to Deep Learning .................. 15"
        cleaned = clean_up_title(text)
        self.assertIn("Introduction", cleaned)
        self.assertIn("Deep", cleaned)
        self.assertNotIn("..................", cleaned)

    def test_strip_ocr_hallucinations(self):
        """Verify repeated character noise is removed cleanly."""
        noisy = "Chapter 2 eeeeeee Neural Networks aaaaaa 42"
        cleaned = strip_ocr_hallucinations(noisy)
        self.assertNotIn("eeeeeee", cleaned)
        self.assertNotIn("aaaaaa", cleaned)
        self.assertIn("Neural Networks 42", cleaned)

class TestLineReconstruction(unittest.TestCase):

    def test_y_center_calculation(self):
        self.assertEqual(compute_y_center(top=100.0, height=20.0), 110.0)

    def test_dynamic_y_tolerance(self):
        heights = [10.0, 20.0, 20.0, 24.0, 50.0]
        self.assertAlmostEqual(compute_dynamic_y_tolerance(heights), 9.0)

    def test_cluster_mixed_font_sizes_same_line(self):
        """Large chapter number (24pt) and smaller title (12pt) cluster onto 1 line."""
        data = [
            {"text": "12", "top": 100, "height": 30, "left": 10, "conf": 90},
            {"text": "Introduction", "top": 110, "height": 15, "left": 50, "conf": 95},
        ]
        df = pd.DataFrame(data)
        lines = cluster_words_into_lines(df, custom_y_tolerance=12.0)
        self.assertEqual(lines, ["12 Introduction"])

    def test_confidence_filtering(self):
        """Tokens with conf < 50 should be discarded."""
        data = [
            {"text": "Valid", "top": 100, "height": 20, "left": 10, "conf": 85},
            {"text": "Noise_eeee", "top": 102, "height": 18, "left": 60, "conf": 20},
        ]
        df = pd.DataFrame(data)
        lines = cluster_words_into_lines(df, custom_y_tolerance=12.0)
        self.assertIn("Valid", lines)
        self.assertNotIn("Noise_eeee", lines)

class TestFuzzyMatchingAndAnchors(unittest.TestCase):

    def test_partial_similarity_exact_and_typos(self):
        title = "1.1 Background and Motivation"
        ocr_page = "Some Header\n1.1 Backgr0und and M0tivation\nParagraph text follows..."
        score = partial_similarity(title, ocr_page)
        self.assertGreaterEqual(score, 0.75)

    def test_multiline_sliding_window(self):
        target = "Chapter 3 Feature Extraction and Classification"
        page_lines = [
            "University Press",
            "Chapter 3",
            "Feature Extraction and Classification",
            "Page 45",
        ]
        matched = find_multiline_heading_on_page(page_lines, target, threshold=0.80)
        self.assertTrue(matched)

class TestPageOffsetCompensator(unittest.TestCase):

    def test_main_page_compensate_constant(self):
        mock_pdf_pages = [
            "Cover",
            "Title Page",
            "TOC Page 1",
            "TOC Page 2",
            "Preface",
            "Foreword",
            "Intro",
            "Intro Part 2",
            "Page 5",
            "Page 6",
            "Page 7",
            "Page 8",
            "Page 9",
            "Page 10",
            "Chapter 1 Introduction to ML",  # Index 14
        ]
        mapping = ("Chapter 1 Introduction to ML", 10)
        offset = main_page_compensate_constant(mock_pdf_pages, mapping, toc_end=3)
        self.assertEqual(offset, 14 - 10)  # Offset = 4

class TestRegionDetection(unittest.TestCase):

    def test_is_toc_by_regex_sparse_rejection(self):
        sparse_lines = ["Copyright 2024", "Page 1"]
        self.assertFalse(is_toc_by_regex(sparse_lines))

    def test_get_toc_region_robust_gap_and_isolation(self):
        candidates = [3,4,5,6,7]
        candidates = self.assertEqual(get_toc_region_robust(candidates, max_gap=1), (3, 7))

        noisy_candidates =  self.assertEqual(get_toc_region_robust(noisy_candidates), (10, 12))

if __name__ == "__main__":
    unittest.main()
