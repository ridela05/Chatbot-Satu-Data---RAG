import unittest

from src.retrieval import hybrid_rank


class HybridRankTests(unittest.TestCase):
    def test_exact_terms_can_promote_a_chunk(self):
        chunks = [
            {"pasal": "Pasal 1", "teks": "Ketentuan umum tentang perencanaan."},
            {"pasal": "Pasal 12C", "teks": "Walidata bertugas mengumpulkan data."},
        ]

        hasil = hybrid_rank("Apa tugas Walidata?", chunks, [0.90, 0.88])

        self.assertEqual(hasil[0], 1)

    def test_dense_order_is_preserved_without_keyword_matches(self):
        chunks = [
            {"pasal": "Pasal 1", "teks": "Perencanaan pembangunan."},
            {"pasal": "Pasal 2", "teks": "Pelaksanaan pembangunan."},
        ]

        hasil = hybrid_rank("Walidata", chunks, [0.80, 0.90])

        self.assertEqual(hasil, [1, 0])

    def test_rejects_mismatched_score_count(self):
        with self.assertRaises(ValueError):
            hybrid_rank("Walidata", [{"teks": "Data"}], [])


if __name__ == "__main__":
    unittest.main()
