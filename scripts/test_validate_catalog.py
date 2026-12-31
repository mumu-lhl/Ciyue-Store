import unittest
from pathlib import Path

from validate_catalog import validate_catalog_data, validate_file


def _item(**overrides):
    item = {
        "id": "translated",
        "type": "hunspell",
        "name": "默认名称",
        "description": "默认描述",
        "author": "Tester",
        "license": "MIT",
        "sourceUrl": "https://example.com",
        "format": "hunspell",
        "source": {
            "type": "github_raw",
            "repo": "a/b",
            "files": ["a.aff", "a.dic"],
        },
    }
    item.update(overrides)
    return item


class ValidateCatalogTest(unittest.TestCase):
    def test_repo_catalog_is_valid(self) -> None:
        catalog_path = Path(__file__).resolve().parent.parent / "catalog.yaml"
        errors = validate_file(catalog_path)
        self.assertEqual(errors, [])

    def test_missing_required_fields_are_reported(self) -> None:
        errors = validate_catalog_data(
            {
                "schemaVersion": 1,
                "items": [
                    {
                        "id": "bad-item",
                        "type": "hunspell",
                        "name": "Missing License",
                        "author": "Tester",
                        "sourceUrl": "https://example.com",
                        "format": "hunspell",
                        "source": {
                            "type": "github_raw",
                            "repo": "a/b",
                            "files": ["a.aff", "a.dic"],
                        },
                    }
                ],
            }
        )
        self.assertTrue(any("license" in e for e in errors))

    def test_duplicate_ids_are_rejected(self) -> None:
        item = {
            "id": "dup",
            "type": "audio",
            "name": "Audio",
            "author": "Tester",
            "license": "MIT",
            "sourceUrl": "https://example.com",
            "format": "audio_zips",
            "source": {"type": "direct", "url": "https://example.com/a.zips"},
        }
        errors = validate_catalog_data({"schemaVersion": 1, "items": [item, item]})
        self.assertTrue(any("duplicate id" in e for e in errors))

    def test_translations_are_accepted(self) -> None:
        errors = validate_catalog_data(
            {
                "schemaVersion": 1,
                "items": [
                    _item(
                        translations={
                            "en": {
                                "name": "English name",
                                "description": "English description",
                            },
                            "zh_TW": {"name": "繁體名稱"},
                            "ja": {"description": "日本語の説明"},
                        }
                    )
                ],
            }
        )
        self.assertEqual(errors, [])

    def test_invalid_translations_are_reported(self) -> None:
        errors = validate_catalog_data(
            {
                "schemaVersion": 1,
                "items": [
                    _item(
                        translations={
                            "en": "not-a-map",
                            "zh_TW": {"name": ""},
                            "bad key": {"name": "Invalid key"},
                            "zh-TW": {"name": "Duplicate"},
                        }
                    )
                ],
            }
        )
        self.assertTrue(any("must be a mapping" in e for e in errors))
        self.assertTrue(
            any(
                "must provide a non-empty 'name' or 'description'" in e
                for e in errors
            )
        )
        self.assertTrue(any("language tag" in e for e in errors))
        self.assertTrue(any("duplicate translation key" in e for e in errors))

    def test_translations_must_be_a_mapping(self) -> None:
        errors = validate_catalog_data(
            {
                "schemaVersion": 1,
                "items": [_item(translations=["en"])],
            }
        )
        self.assertTrue(any("'translations' must be a mapping" in e for e in errors))

    def test_top_level_name_validation(self) -> None:
        valid = validate_catalog_data(
            {"schemaVersion": 1, "name": "Community Store", "items": []}
        )
        self.assertEqual(valid, [])

        invalid = validate_catalog_data(
            {"schemaVersion": 1, "name": "   ", "items": []}
        )
        self.assertTrue(any("'name'" in e for e in invalid))

    def test_ocr_model_item_is_accepted(self) -> None:
        errors = validate_catalog_data(
            {
                "schemaVersion": 1,
                "items": [
                    {
                        "id": "ppocr-v6-small",
                        "type": "ocr_model",
                        "name": "PP-OCRv6 Small",
                        "author": "PaddleOCR",
                        "license": "Apache-2.0",
                        "sourceUrl": "https://huggingface.co/PaddlePaddle/PP-OCRv6_small_rec_onnx",
                        "languages": ["en", "zh", "ja"],
                        "format": "ppocr",
                        "extract": False,
                        "recommended": True,
                        "scripts": ["latin", "chinese", "japanese"],
                        "source": {
                            "type": "direct",
                            "files": [
                                {
                                    "url": "https://huggingface.co/PaddlePaddle/PP-OCRv6_tiny_det_onnx/resolve/main/inference.onnx",
                                    "filename": "det.onnx",
                                },
                                {
                                    "url": "https://huggingface.co/PaddlePaddle/PP-OCRv6_small_rec_onnx/resolve/main/inference.onnx",
                                    "filename": "rec.onnx",
                                },
                                {
                                    "url": "https://huggingface.co/PaddlePaddle/PP-OCRv6_small_rec_onnx/resolve/main/inference.yml",
                                    "filename": "inference.yml",
                                },
                            ],
                        },
                    }
                ],
            }
        )
        self.assertEqual(errors, [])

    def test_ocr_model_requires_scripts(self) -> None:
        errors = validate_catalog_data(
            {
                "schemaVersion": 1,
                "items": [
                    _item(
                        id="ocr-no-scripts",
                        type="ocr_model",
                        format="ppocr",
                        source={
                            "type": "direct",
                            "files": [
                                {
                                    "url": "https://example.com/det.onnx",
                                    "filename": "det.onnx",
                                }
                            ],
                        },
                    )
                ],
            }
        )
        self.assertTrue(any("scripts" in e for e in errors))

    def test_ocr_model_recommended_must_be_boolean(self) -> None:
        errors = validate_catalog_data(
            {
                "schemaVersion": 1,
                "items": [
                    _item(
                        id="ocr-bad-recommended",
                        type="ocr_model",
                        format="ppocr",
                        recommended="yes",
                        scripts=["latin"],
                        source={
                            "type": "direct",
                            "files": [
                                {
                                    "url": "https://example.com/det.onnx",
                                    "filename": "det.onnx",
                                }
                            ],
                        },
                    )
                ],
            }
        )
        self.assertTrue(any("'recommended'" in e for e in errors))

    def test_direct_filename_must_be_non_empty(self) -> None:
        errors = validate_catalog_data(
            {
                "schemaVersion": 1,
                "items": [
                    _item(
                        source={
                            "type": "direct",
                            "files": [
                                {
                                    "url": "https://example.com/file.bin",
                                    "filename": " ",
                                }
                            ],
                        }
                    )
                ],
            }
        )
        self.assertTrue(any("'filename'" in e for e in errors))

    def test_translation_model_bergamot_with_digests_is_accepted(self) -> None:
        item = _item(
            item_type="translation_model",
            item_format="bergamot",
            source={
                "type": "direct",
                "files": [
                    {
                        "url": "https://example.com/model.bin.gz",
                        "filename": "model.bin.gz",
                        "sha256": "a" * 64,
                        "bytes": 1024,
                    }
                ],
            },
        )
        self.assertEqual(validate_catalog_data({"schemaVersion": 1, "items": [item]}), [])

    def test_direct_file_sha256_and_bytes_are_validated(self) -> None:
        for bad in ({"sha256": "not-hex"}, {"sha256": "a" * 63}, {"bytes": 0}, {"bytes": -1}):
            entry = {"url": "https://example.com/f.bin", "filename": "f.bin"}
            entry.update(bad)
            item = _item(
                source={"type": "direct", "files": [entry]},
            )
            errors = validate_catalog_data({"schemaVersion": 1, "items": [item]})
            self.assertTrue(errors, msg=f"expected error for {bad}")


if __name__ == "__main__":
    unittest.main()
