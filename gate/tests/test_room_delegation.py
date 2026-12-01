from dataclasses import replace
import unittest

from gate.room_delegation import (
    Action,
    Decision,
    Effect,
    ItemKind,
    KnownTargets,
    Mode,
    Outcome,
    Permission,
    RoomPolicy,
    Rule,
    Scope,
    decide,
)


def only(*identifiers):
    return Scope(frozenset(identifiers))


KNOWN = KnownTargets(
    rooms=frozenset({"management", "workroom", "other-room"}),
    employees=frozenset({"sample-agent-a", "sample-agent-b"}),
    tools=frozenset({"sample-x", "sample-y"}),
    guidebooks=frozenset({"sample-x"}),
)
TOOL_X = Permission(ItemKind.TOOL, only("sample-x"), "sample-agent-a")
TOOL_Y = replace(TOOL_X, items=only("sample-y"))
REVOKE_X = Rule(
    origin_room_id="management",
    rooms=only("workroom"),
    action=Action.REVOKE,
    mode=Mode.DIRECT,
    employees=only("sample-agent-a"),
    kind=ItemKind.TOOL,
    items=only("sample-x"),
)
EDIT_INSTRUCTIONS = Rule(
    origin_room_id="management",
    rooms=only("workroom"),
    action=Action.EDIT_INSTRUCTIONS,
    mode=Mode.DIRECT,
    employees=None,
    kind=None,
    items=None,
)


class RoomDelegationTests(unittest.TestCase):
    def decide(self, **overrides):
        return decide(**{
            "origin_room_id": "management",
            "is_current_member": True,
            "rules": (REVOKE_X,),
            "target_room_id": "workroom",
            "before": RoomPolicy("기존 지침", (TOOL_X,)),
            "after": RoomPolicy("기존 지침"),
            "known": KNOWN,
            **overrides,
        })

    def test_exact_revoke_returns_the_effect(self):
        self.assertEqual(self.decide(), Decision(
            Outcome.DIRECT,
            (Effect(Action.REVOKE, "sample-agent-a", ItemKind.TOOL, "sample-x"),),
        ))

    def test_outside_any_dimension_is_denied(self):
        for label, overrides in (
            ("item", {"before": RoomPolicy("기존 지침", (TOOL_Y,))}),
            ("kind", {"before": RoomPolicy("기존 지침", (replace(TOOL_X, kind=ItemKind.GUIDEBOOK),))}),
            ("action", {"before": RoomPolicy("기존 지침"), "after": RoomPolicy("기존 지침", (TOOL_X,))}),
            ("target room", {"target_room_id": "other-room"}),
            ("origin room", {"origin_room_id": "other-room"}),
            ("unverified origin", {"origin_room_id": None}),
            ("membership", {"is_current_member": False}),
            ("employee", {"before": RoomPolicy("기존 지침", (replace(TOOL_X, employee_id="sample-agent-b"),))}),
        ):
            with self.subTest(label=label):
                self.assertIs(self.decide(**overrides).outcome, Outcome.DENIED)

    def test_unknown_ids_are_denied_under_explicit_all(self):
        wildcard = Scope(all_ids=True)
        rule = replace(REVOKE_X, rooms=wildcard, employees=wildcard, items=wildcard)
        for overrides in (
            {"target_room_id": "missing-room"},
            {"before": RoomPolicy("기존 지침", (replace(TOOL_X, employee_id="missing-agent"),))},
            {"before": RoomPolicy("기존 지침", (replace(TOOL_X, items=only("missing-tool")),))},
        ):
            with self.subTest(overrides=overrides):
                self.assertEqual(self.decide(rules=(rule,), **overrides), Decision(Outcome.DENIED))

    def test_proposal_rule_and_direct_rule_for_the_same_effect(self):
        proposal = replace(REVOKE_X, mode=Mode.PROPOSAL)
        self.assertIs(self.decide(rules=(proposal,)).outcome, Outcome.PROPOSAL)
        self.assertIs(self.decide(rules=(proposal, REVOKE_X)).outcome, Outcome.DIRECT)

    def test_partial_matches_do_not_combine(self):
        rules = (
            replace(REVOKE_X, items=only("sample-y")),
            replace(REVOKE_X, employees=only("sample-agent-b")),
        )
        self.assertIs(self.decide(rules=rules).outcome, Outcome.DENIED)

    def test_replacement_requires_both_revoke_and_grant(self):
        after = RoomPolicy("기존 지침", (TOOL_Y,))
        expected_effects = (
            Effect(Action.REVOKE, "sample-agent-a", ItemKind.TOOL, "sample-x"),
            Effect(Action.GRANT, "sample-agent-a", ItemKind.TOOL, "sample-y"),
        )
        grant = replace(REVOKE_X, action=Action.GRANT, items=only("sample-y"))
        for rules, expected in (
            ((REVOKE_X,), Outcome.DENIED),
            ((REVOKE_X, replace(grant, mode=Mode.PROPOSAL)), Outcome.PROPOSAL),
            ((REVOKE_X, grant), Outcome.DIRECT),
        ):
            with self.subTest(expected=expected):
                self.assertEqual(self.decide(rules=rules, after=after), Decision(expected, expected_effects))

    def test_empty_scopes_are_not_wildcards(self):
        for axis in ("rooms", "employees", "items"):
            with self.subTest(axis=axis):
                self.assertIs(self.decide(rules=(replace(REVOKE_X, **{axis: Scope()}),)).outcome, Outcome.DENIED)
                self.assertIs(
                    self.decide(rules=(replace(REVOKE_X, **{axis: Scope(all_ids=True)}),)).outcome,
                    Outcome.DIRECT,
                )

    def test_finite_rules_never_cover_expansion_to_an_entire_kind(self):
        after = RoomPolicy("기존 지침", (replace(TOOL_X, items=Scope(all_ids=True)),))
        grant = replace(REVOKE_X, action=Action.GRANT, items=only("sample-x", "sample-y"))
        effects = (Effect(Action.GRANT, "sample-agent-a", ItemKind.TOOL, excluded_ids=frozenset({"sample-x"})),)
        self.assertEqual(self.decide(rules=(grant,), after=after), Decision(Outcome.DENIED, effects))
        wildcard_grant = replace(grant, items=Scope(all_ids=True))
        self.assertEqual(self.decide(rules=(wildcard_grant,), after=after), Decision(Outcome.DIRECT, effects))

    def test_room_permission_does_not_match_an_employee_scope(self):
        room_permission = replace(TOOL_X, employee_id=None)
        before = RoomPolicy("기존 지침", (room_permission,))
        self.assertIs(self.decide(before=before).outcome, Outcome.DENIED)
        self.assertIs(self.decide(before=before, rules=(replace(REVOKE_X, employees=None),)).outcome, Outcome.DIRECT)

    def test_narrowing_a_room_policy_preserves_the_selected_item_and_other_kind(self):
        guide = Permission(ItemKind.GUIDEBOOK, only("sample-x"), None)
        before = RoomPolicy("기존 지침", (replace(guide, items=Scope(all_ids=True)), TOOL_X))
        after = RoomPolicy("기존 지침", (guide, TOOL_X))
        rule = replace(REVOKE_X, employees=None, kind=ItemKind.GUIDEBOOK, items=Scope(all_ids=True))
        self.assertEqual(self.decide(rules=(rule,), before=before, after=after), Decision(
            Outcome.DIRECT,
            (Effect(Action.REVOKE, kind=ItemKind.GUIDEBOOK, excluded_ids=frozenset({"sample-x"})),),
        ))

    def test_instruction_changes_do_not_hide_permission_changes(self):
        after = RoomPolicy("새 지침")
        expected = (
            Effect(Action.EDIT_INSTRUCTIONS, instructions=("기존 지침", "새 지침")),
            Effect(Action.REVOKE, "sample-agent-a", ItemKind.TOOL, "sample-x"),
        )
        self.assertEqual(self.decide(rules=(EDIT_INSTRUCTIONS,), after=after), Decision(Outcome.DENIED, expected))
        self.assertEqual(self.decide(
            rules=(EDIT_INSTRUCTIONS, REVOKE_X), after=after,
        ), Decision(Outcome.DIRECT, expected))
        self.assertEqual(self.decide(
            rules=(EDIT_INSTRUCTIONS,), after=RoomPolicy("새 지침", (TOOL_X,)),
        ), Decision(Outcome.DIRECT, expected[:1]))

    def test_edit_cannot_change_delegation_in_either_room(self):
        for target in ("management", "workroom"):
            with self.subTest(target=target):
                new_rule = replace(REVOKE_X, origin_room_id=target)
                decision = self.decide(
                    rules=(replace(EDIT_INSTRUCTIONS, rooms=Scope(all_ids=True)),),
                    target_room_id=target,
                    before=RoomPolicy("기존 지침"),
                    after=RoomPolicy("새 지침", delegations=(new_rule,)),
                )
                self.assertIs(decision.outcome, Outcome.DENIED)
                self.assertIn(Effect(Action.CHANGE_DELEGATION), decision.effects)

    def test_equivalent_candidates_have_no_effects(self):
        before = RoomPolicy("기존 지침", (TOOL_X, replace(TOOL_X, items=only(), kind=ItemKind.GUIDEBOOK)))
        after = RoomPolicy("기존 지침", (TOOL_X, TOOL_X))
        self.assertEqual(self.decide(before=before, after=after), Decision(Outcome.DENIED))

    def test_malformed_rules_and_conflicting_permission_records_are_denied(self):
        for rule in (
            replace(REVOKE_X, items=Scope(frozenset({"sample-x"}), all_ids=True)),
            replace(REVOKE_X, action=Action.CHANGE_DELEGATION),
            replace(REVOKE_X, items=None),
        ):
            with self.subTest(rule=rule):
                self.assertEqual(self.decide(rules=(rule,)), Decision(Outcome.DENIED))
        self.assertEqual(self.decide(before=RoomPolicy("기존 지침", (TOOL_X, TOOL_Y))), Decision(Outcome.DENIED))
