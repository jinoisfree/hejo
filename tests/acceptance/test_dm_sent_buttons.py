"""Approval controls on incoming notices, using synthetic journal rows only."""
import unittest

from gate.history import HistoryIndex


def notice(seq, state):
    return dict(v=1, type="message", seq=seq, msg_id=f"notice-{seq}",
                employee="fixture", thread="fixture-thread", role="employee",
                text="문의가 도착했습니다", files=[], buttons=[], reply_state=state,
                ts="2026-01-01T00:00:00Z")


class SentButtons(unittest.TestCase):
    def setUp(self):
        self.index = HistoryIndex()

    def buttons(self, seq):
        rendered = self.index.present(f"notice-{seq}", defer_ready=True)
        return [button["label"] for button in rendered["buttons"]]

    def test_already_closed(self):
        self.index.apply(notice(1, "closed"))
        self.assertEqual(self.index.present("notice-1", defer_ready=True)["text"], "문의가 도착했습니다")
        self.assertEqual(self.buttons(1), [])

    def test_success_retires_only_original_controls(self):
        self.index.apply(notice(1, "asked"))
        self.index.apply(notice(2, "asked"))
        self.index.apply(dict(notice(3, None), text="답변 발송 성공"))
        self.index.apply(dict(type="edit", seq=4, msg_id="notice-1",
                              text="처리 완료 · 문의가 도착했습니다", buttons=[]))
        self.index.apply(dict(type="state", seq=5, msg_id="notice-1", reply_state="closed"))
        self.assertEqual(self.index.present("notice-1", defer_ready=True)["text"],
                         "처리 완료 · 문의가 도착했습니다")
        self.assertEqual(self.index.present("notice-3", defer_ready=True)["text"], "답변 발송 성공")
        self.assertEqual(self.buttons(2), ["승인", "거절", "의견", "확인"])
        self.assertEqual(self.index.button_change(5), [])
        self.assertEqual(self.buttons(1), [])

    def test_result_text_cannot_close_a_pending_request(self):
        for outcome in ("전송 실패", "일부만 발송했습니다", "전송 결과를 확인할 수 없습니다"):
            with self.subTest(outcome=outcome):
                self.index = HistoryIndex()
                self.index.apply(notice(1, "asked"))
                self.index.apply(dict(notice(2, None), text=outcome))
                self.assertEqual(self.buttons(1), ["승인", "거절", "의견", "확인"])
                self.assertEqual(self.index.present("notice-2", defer_ready=True)["text"], outcome)

    def test_reopening_restores_live_defaults(self):
        self.index.apply(notice(1, "closed"))
        self.index.apply(dict(type="state", seq=2, msg_id="notice-1", reply_state="asked"))
        self.assertEqual(self.buttons(1), ["승인", "거절", "의견", "확인"])
        self.assertEqual(self.index.button_change(2),
                         self.index.present("notice-1", defer_ready=True)["buttons"])

    def test_explicit_draft_and_result_labels(self):
        for seq, labels in enumerate((["승인", "거절", "의견"], ["확인", "되돌리기"]), start=1):
            with self.subTest(labels=labels):
                controls = [dict(label=label, id=f"fixture-{n}", kind="reply")
                            for n, label in enumerate(labels)]
                self.index.apply(dict(notice(seq, "asked"), buttons=controls))
                self.assertEqual(self.buttons(seq), labels)


if __name__ == "__main__":
    unittest.main()
