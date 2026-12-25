# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: MIT-0

"""Canonical terminology shared by report translation catalogs."""

import json
import re
import unittest
from pathlib import Path
from types import SimpleNamespace

from observability_assessment.reporting.i18n import translate
from observability_assessment.reporting.i18n_ja import TRANSLATIONS
from observability_assessment.scoring.questions import QuestionScoringMixin


PROACTIVE_BEFORE = {
    "Deploy anomaly detection alarms at scale with proper band tuning to proactively identify issues before customers notice.": "顧客が気付く前に",
    "Create synthetic canaries that run on a regular schedule to proactively test your application endpoints before users report issues.": "ユーザーが問題を報告する前に",
    "Create anomaly detection alarms on user experience metrics to proactively detect degradation before users complain.": "ユーザーから苦情が届く前に",
}

FEATURE_TERMS = (
    (r"composite alarms?", "複合アラーム"),
    (r"metric filters?", "メトリクスフィルター"),
    (r"subscription filters?", "サブスクリプションフィルター"),
    (r"field indexes", "フィールドインデックス"),
    (r"field index policies", "フィールドインデックスポリシー"),
    (r"CloudWatch agent", "CloudWatch エージェント"),
    (r"cross-account observability", "CloudWatch クロスアカウントオブザーバビリティ"),
    (r"centralization", "一元化"),
    (r"centralized (?:metric |trace )?collection", "一元収集"),
    (r"anomaly detectors?", "異常ディテクター"),
    (r"pattern analytics", "パターン分析"),
    (r"Patterns tab", "[パターン] タブ"),
    (r"target tracking", "ターゲット追跡スケーリング"),
    (r"step scaling", "ステップスケーリング"),
    # AWS Japanese docs call the feature "Metric Math" and its expressions メトリクス数式.
    (r"metric math expressions?", "メトリクス数式"),
    (r"metric math(?! expressions?)", "Metric Math"),
    (r"automation runbooks?", "Automation ランブック"),
    (r"\b(?:canary|canaries)\b", "Canary"),
    (r"metric streams", "Metric Streams"),
    (r"sampling rules", "X-Ray のサンプリングルール"),
    (
        r"(?:EKS.*add-on|CloudWatch Observability add-on)",
        "CloudWatch Observability EKS アドオン",
    ),
)


def assert_feature_terms(test, catalog):
    for pattern, term in FEATURE_TERMS:
        for source, japanese in catalog.items():
            if re.search(pattern, source, re.IGNORECASE):
                with test.subTest(source=source, term=term):
                    test.assertIn(term, japanese)
                    if term not in ("Metric Math", "Metric Streams", "Canary"):
                        test.assertNotRegex(japanese, f"(?i){pattern}")
    for source, japanese in catalog.items():
        with test.subTest(source=source):
            test.assertNotRegex(japanese, "検出エビデンス|検出コマンド")


MATURITY_LABELS = ("Reactive", "Proactive", "Autonomous")


def assert_proactive_terms(test, catalog):
    for source, japanese in catalog.items():
        with test.subTest(source=source):
            test.assertNotRegex(japanese, "予防的|予防型")
            if source in MATURITY_LABELS:
                # Maturity band labels stay in English in Japanese reports.
                test.assertEqual(japanese, source)
            elif "proactive" in source.lower():
                if source in PROACTIVE_BEFORE:
                    test.assertIn(PROACTIVE_BEFORE[source], japanese)
                else:
                    test.assertIn("プロアクティブ", japanese)


def ui_catalogs():
    source = (Path(__file__).resolve().parents[1] / "report_ui/src/i18n.ts").read_text()
    return [
        json.loads(re.search(pattern, source, re.DOTALL).group(1))
        for pattern in (
            r"export const en = (\{.*?\n\});",
            r"export const ja: Messages = (\{.*?\n\});",
        )
    ]


class ReportLanguageReviewTests(unittest.TestCase):
    def test_python_feature_terms_match_source(self):
        assert_feature_terms(self, TRANSLATIONS)

    def test_ui_discovery_evidence_terms_match_source(self):
        english, japanese = ui_catalogs()
        assert_feature_terms(self, {key: japanese[key] for key in english})
        for source in english:
            if "discovery evidence" in source:
                with self.subTest(source=source):
                    self.assertIn(
                        "ディスカバリーチェックのエビデンス", japanese[source]
                    )
        self.assertEqual(
            japanese["Copy discovery command"],
            "ディスカバリーチェックのコマンドをコピー",
        )

    def test_python_proactive_translation_matches_source(self):
        assert_proactive_terms(self, TRANSLATIONS)

    def test_ui_proactive_translation_matches_source(self):
        english, japanese = ui_catalogs()
        self.assertEqual(japanese.keys(), english.keys())
        assert_proactive_terms(self, {key: japanese[key] for key in english})

    def test_ui_placeholders_match_english_values(self):
        english, japanese = ui_catalogs()
        for source, value in english.items():
            with self.subTest(source=source):
                self.assertEqual(
                    set(re.findall(r"\{\w+\}", japanese[source])),
                    set(re.findall(r"\{\w+\}", value)),
                )

    def test_generic_level_descriptions_use_polite_state_pattern(self):
        english, japanese = ui_catalogs()
        starts = (
            "Basic or limited use of the practice",
            "Broader adoption or an additional capability",
            "More advanced coverage, analysis",
            "The strongest criteria defined for that question",
        )
        sources = [key for key in english if key.startswith(starts)]
        self.assertEqual(len(sources), 4)
        for source in sources:
            with self.subTest(source=source):
                for sentence in japanese[source].rstrip("。").split("。"):
                    self.assertRegex(sentence, r"(です|ます)$")
                self.assertNotRegex(japanese[source], r"(使用|基準)です")

    def test_maturity_descriptions_use_plain_state_pattern(self):
        assessment = QuestionScoringMixin()
        assessment.results = SimpleNamespace(assessment_checks=[])
        assessment.setup_assessment_questions()
        descriptions = [
            source
            for question in assessment.results.assessment_checks
            for source in question.maturity_descriptions.values()
        ]
        self.assertEqual(len(descriptions), 68)
        invalid = {
            source: TRANSLATIONS[source]
            for source in descriptions
            if not TRANSLATIONS[source].endswith(
                ("している", "ていない", "ある", "できる")
            )
            or any(word in TRANSLATIONS[source] for word in ("です", "ます", "。"))
        }
        self.assertEqual(invalid, {})
        references = {
            "Basic log groups exist, some services logging": "基本的なロググループがあり、一部のサービスでログを記録している",
            "Logging on at least half of compute types in use, with structured JSON or two or more compute types logging": "使用中のコンピュート種別の半数以上でログを記録し、さらに構造化 JSON を使用しているか、ログを記録しているコンピュート種別が 2 種類以上ある",
            "Logging on at least 75% of compute types in use, structured JSON, and cross-account or cross-Region centralization": "使用中のコンピュート種別の 75% 以上でログを記録し、さらに構造化 JSON を使用し、アカウント間またはリージョン間でログを一元化している",
        }
        for source, reference in references.items():
            with self.subTest(source=source):
                self.assertEqual(TRANSLATIONS[source], reference)
        for source in descriptions:
            if source.startswith("Level 3 plus"):
                self.assertTrue(
                    TRANSLATIONS[source].startswith("レベル 3 を満たし、さらに")
                )

    def test_catalog_uses_canonical_discovery_check_term(self):
        for source in ("Discovery check", "Discovery checks"):
            with self.subTest(source=source):
                self.assertEqual(translate(source, "ja"), "ディスカバリーチェック")
                self.assertEqual(translate(source, "en"), source)
