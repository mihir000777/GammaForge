"""
grammaforge/core/validators.py

Generic semantic validator driven by spec.yaml.
Operates on Lark parse trees using rule names from the spec.
No DSL-specific logic is hardcoded here.

Supported rule types:
  - declared_before_use
  - unique_names
  - type_check
  - value_range
  - required_child
  - references_defined  (every used name is defined somewhere, in any order)
  - forbid_pattern
  - operand_types       (names and literals used together have agreeing types)

A spec that uses any other rule type, or leaves out a field its rule needs, is
rejected with a ValueError when the validator is created, so a typo can never
silently switch a check off.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
import lark
from lark import Tree, Token


class SemanticValidator:
    """
    Loads semantic rules from spec.yaml and validates a parse tree.
    Returns a list of error strings; empty list = all checks passed.
    """

    # rule type -> the fields it cannot work without
    RULE_TYPES = {
        "declared_before_use": ("declare_node", "use_node"),
        "unique_names": ("node",),
        "type_check": ("operator_node",),
        "value_range": ("node",),
        "required_child": ("parent_node", "child_node"),
        "references_defined": ("define_node", "use_node"),
        "forbid_pattern": ("node", "regex"),
        "operand_types": ("nodes", "declare_node", "type_node", "types"),
    }

    def __init__(self, spec_path: Path) -> None:
        self._spec = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
        self._rules: list[dict] = self._spec.get("semantic_rules") or []
        unknown = sorted({str(r.get("type", "")) for r in self._rules} - set(self.RULE_TYPES))
        if unknown:
            raise ValueError(
                f"{spec_path}: unknown semantic rule type(s): {', '.join(map(repr, unknown))}. "
                f"Supported types: {', '.join(sorted(self.RULE_TYPES))}"
            )
        for i, rule in enumerate(self._rules, 1):
            missing = [k for k in self.RULE_TYPES[rule["type"]] if k not in rule]
            if missing:
                raise ValueError(f"{spec_path}: semantic rule {i} ({rule['type']}) needs: {', '.join(missing)}")
        self.description: str = self._spec.get("description", "")
        self.dsl_name: str = self._spec.get("name", spec_path.parent.name)

    # ------------------------------------------------------------------
    # Public
    # ------------------------------------------------------------------

    def validate(self, tree: lark.Tree, source: str) -> list[str]:
        """Run all semantic rules; return list of errors (empty = pass)."""
        errors: list[str] = []
        for rule in self._rules:
            rtype = rule.get("type", "")
            try:
                if rtype == "declared_before_use":
                    errors.extend(self._check_declared_before_use(tree, rule))
                elif rtype == "unique_names":
                    errors.extend(self._check_unique_names(tree, rule))
                elif rtype == "type_check":
                    errors.extend(self._check_type_check(tree, rule))
                elif rtype == "value_range":
                    errors.extend(self._check_value_range(tree, rule))
                elif rtype == "required_child":
                    errors.extend(self._check_required_child(tree, rule))
                elif rtype == "references_defined":
                    errors.extend(self._check_references_defined(tree, rule))
                elif rtype == "forbid_pattern":
                    errors.extend(self._check_forbid_pattern(tree, rule))
                elif rtype == "operand_types":
                    errors.extend(self._check_operand_types(tree, rule))
            except Exception as exc:  # noqa: BLE001
                errors.append(f"[validator-error] {rtype}: {exc}")
        return errors

    # ------------------------------------------------------------------
    # Rule implementations
    # ------------------------------------------------------------------

    def _check_declared_before_use(self, tree: lark.Tree, rule: dict) -> list[str]:
        """
        Every identifier used in a 'use_node' must have been declared
        in a 'declare_node' earlier in the program (document order).
        """
        declare_node: str = rule["declare_node"]
        use_node: str = rule["use_node"]
        field: str = rule.get("field", "name")

        declared: set[str] = set()
        errors: list[str] = []

        for subtree in tree.iter_subtrees_topdown():
            if subtree.data == declare_node:
                name = self._get_field(subtree, field)
                if name:
                    declared.add(name)
            elif subtree.data == use_node:
                errors.extend(
                    f"[declared_before_use] '{name}' used in '{use_node}' "
                    f"before declaration in '{declare_node}'"
                    for name in self._get_fields(subtree, field) if name not in declared
                )
        return errors

    def _check_unique_names(self, tree: lark.Tree, rule: dict) -> list[str]:
        """
        Within a scope, all values of 'field' under 'node' must be unique.
        """
        node: str = rule["node"]
        field: str = rule.get("field", "name")

        seen: list[str] = []
        errors: list[str] = []

        for subtree in tree.iter_subtrees_topdown():
            if subtree.data == node:
                name = self._get_field(subtree, field)
                if name:
                    if name in seen:
                        errors.append(
                            f"[unique_names] Duplicate {node} name: '{name}'"
                        )
                    else:
                        seen.append(name)
        return errors

    def _check_type_check(self, tree: lark.Tree, rule: dict) -> list[str]:
        """
        For each operator_node, check that operand types match the type_table.
        type_table: {operator_value: [allowed_operand_types, ...]}
        """
        operator_node: str = rule["operator_node"]
        operand_nodes: list[str] = rule.get("operand_nodes", [])
        type_table: dict = rule.get("type_table", {})

        errors: list[str] = []

        for subtree in tree.iter_subtrees_topdown():
            if subtree.data == operator_node:
                op_val = self._get_first_token(subtree)
                if op_val and op_val in type_table:
                    allowed = type_table[op_val]
                    for opnd_name in operand_nodes:
                        for opnd_tree in subtree.find_data(opnd_name):
                            opnd_type = self._get_first_token(opnd_tree)
                            if opnd_type and opnd_type not in allowed:
                                errors.append(
                                    f"[type_check] Operator '{op_val}' "
                                    f"got disallowed operand type '{opnd_type}'"
                                )
        return errors

    def _check_value_range(self, tree: lark.Tree, rule: dict) -> list[str]:
        """
        For each occurrence of 'node', the first INT/FLOAT token must be
        within [min, max].
        """
        node: str = rule["node"]
        min_val: float = rule.get("min", float("-inf"))
        max_val: float = rule.get("max", float("inf"))

        errors: list[str] = []

        field = rule.get("field")
        for subtree in tree.iter_subtrees_topdown():
            if subtree.data == node:
                # Only the node's OWN value tokens (direct children), not numbers in
                # nested statements, e.g. PERFORM 5 TIMES ... MOVE 750 ... END-PERFORM
                own = [c for c in subtree.children if isinstance(c, Token)
                       and (field is None or c.type == field)]
                for token in own:
                    try:
                        val = float(token)
                        if not (min_val <= val <= max_val):
                            errors.append(
                                f"[value_range] {node} value {val} "
                                f"out of range [{min_val}, {max_val}]"
                            )
                    except (ValueError, TypeError):
                        pass  # non-numeric tokens ignored
        return errors

    def _check_required_child(self, tree: lark.Tree, rule: dict) -> list[str]:
        """
        Each occurrence of 'parent_node' must contain at least one 'child_node'.
        """
        parent_node: str = rule["parent_node"]
        child_node: str = rule["child_node"]

        errors: list[str] = []

        for subtree in tree.iter_subtrees_topdown():
            if subtree.data == parent_node:
                found = any(subtree.find_data(child_node))
                if not found:
                    errors.append(
                        f"[required_child] '{parent_node}' must contain "
                        f"at least one '{child_node}'"
                    )
        return errors

    def _check_references_defined(self, tree: lark.Tree, rule: dict) -> list[str]:
        """
        Every name used in a 'use_node' must be defined by a 'define_node'
        somewhere in the program (document order does not matter).
        """
        define_node: str = rule["define_node"]
        use_node: str = rule["use_node"]
        field: str = rule.get("field", "name")

        defined = {self._get_field(t, field) for t in tree.find_data(define_node)}
        errors: list[str] = []

        for subtree in tree.iter_subtrees_topdown():
            if subtree.data == use_node:
                errors.extend(
                    f"[references_defined] '{name}' in '{use_node}' "
                    f"is never defined by a '{define_node}'"
                    for name in self._get_fields(subtree, field) if name not in defined
                )
        return errors

    def _check_forbid_pattern(self, tree: lark.Tree, rule: dict) -> list[str]:
        """
        Generic constraint: the space-joined token text of every `node` must NOT
        match `regex` (e.g. a numeric PIC 9 item with a string VALUE).
        """
        import re
        node: str = rule["node"]
        pattern = re.compile(rule["regex"])
        msg = rule.get("message", f"forbidden pattern in {node}")
        errors: list[str] = []
        for subtree in tree.iter_subtrees_topdown():
            if subtree.data == node:
                text = " ".join(str(t) for t in subtree.scan_values(lambda _: True))
                if pattern.search(text):
                    errors.append(f"[forbid_pattern] {msg}: '{text}'")
        return errors

    def _check_operand_types(self, tree: lark.Tree, rule: dict) -> list[str]:
        """
        Every name and literal inside each of `nodes` must have a type in `allow`, or,
        without `allow`, they must all have the same type. A name's type is the key in
        `types` whose regex matches the `type_node` text of its `declare_node`; a
        literal's type comes from `literals`. Undeclared names are left to other rules.
        """
        import re
        declare_node: str = rule["declare_node"]
        type_node: str = rule["type_node"]
        field: str = rule.get("field", "name")
        types = {t: re.compile(rx) for t, rx in rule["types"].items()}
        literals: dict[str, str] = rule.get("literals", {})
        allow: list[str] | None = rule.get("allow")

        declared: dict[str, str] = {}
        for item in tree.find_data(declare_node):
            name = self._get_field(item, field)
            for clause in item.find_data(type_node):
                text = " ".join(str(t) for t in clause.scan_values(lambda _: True))
                found = next((t for t, rx in types.items() if rx.search(text)), None)
                if name and found:
                    declared[name] = found

        errors: list[str] = []
        for subtree in tree.iter_subtrees_topdown():
            if subtree.data not in rule["nodes"]:
                continue
            operands: list[tuple[str, str]] = []
            for tok in subtree.scan_values(lambda _: True):
                kind = literals.get(tok.type) or declared.get(str(tok))
                if kind:
                    operands.append((str(tok), kind))
            if allow is not None:
                errors.extend(f"[operand_types] '{text}' in '{subtree.data}' is {kind}, "
                              f"expected {' or '.join(allow)}"
                              for text, kind in operands if kind not in allow)
            elif len({kind for _, kind in operands}) > 1:
                errors.append(f"[operand_types] '{subtree.data}' mixes types: "
                              + ", ".join(f"'{text}' is {kind}" for text, kind in operands))
        return errors

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _get_field(self, subtree: lark.Tree, field: str) -> str | None:
        """The first name in a node: the one a declaration declares."""
        return next(iter(self._get_fields(subtree, field)), None)

    def _get_fields(self, subtree: lark.Tree, field: str) -> list[str]:
        """
        Every name directly inside a node, e.g. both accounts of
        `transfer 5 from a to b`. Looks for tokens matching 'field' (or any
        CNAME/NAME/IDENT-like token) first, then for subtrees named 'field'.
        """
        # 1. Direct token children whose type matches field
        names = [str(c) for c in subtree.children if isinstance(c, Token)
                 and (c.type.lower() == field or c.type in ("CNAME", "NAME", "IDENT", "IDENTIFIER"))]
        if names:
            return names

        # 2. Subtrees whose data matches field
        firsts = [self._get_first_token(c) for c in subtree.children
                  if isinstance(c, Tree) and c.data == field]
        return [str(t) for t in firsts if t]

    def _get_first_token(self, subtree: lark.Tree) -> str | None:
        for tok in subtree.scan_values(lambda _: True):
            return tok
        return None

    def spec_declare_rules(self) -> dict[str, str]:
        """
        Returns {rule_name: category} for declared_before_use specs.
        Used by the sampler for symbol-table awareness.
        """
        result: dict[str, str] = {}
        for rule in self._rules:
            if rule.get("type") == "declared_before_use":
                result[rule["declare_node"]] = rule.get("field", "name")
        return result

    def spec_use_rules(self) -> dict[str, str]:
        """
        Returns {rule_name: category} for use-nodes from declared_before_use specs.
        """
        result: dict[str, str] = {}
        for rule in self._rules:
            if rule.get("type") == "declared_before_use":
                result[rule["use_node"]] = rule.get("field", "name")
        return result

    def spec_unique_rules(self) -> set[str]:
        """Rule names whose identifier must be unique within a program."""
        return {r["node"] for r in self._rules if r.get("type") == "unique_names"}

    def spec_required_children(self) -> dict[str, list[str]]:
        """{parent_rule: [required child rules]} from required_child specs."""
        out: dict[str, list[str]] = {}
        for r in self._rules:
            if r.get("type") == "required_child":
                out.setdefault(r["parent_node"], []).append(r["child_node"])
        return out

    def spec_reference_rules(self) -> dict[str, str]:
        """{use_node: define_node} from references_defined specs."""
        return {r["use_node"]: r["define_node"] for r in self._rules
                if r.get("type") == "references_defined"}

    def spec_forbidden_patterns(self) -> dict[str, list[str]]:
        """{node: [regex, ...]} from forbid_pattern specs."""
        out: dict[str, list[str]] = {}
        for r in self._rules:
            if r.get("type") == "forbid_pattern":
                out.setdefault(r["node"], []).append(r["regex"])
        return out

    def spec_operand_types(self) -> list[dict]:
        """The operand_types rules, so the sampler can keep operand types in agreement."""
        return [r for r in self._rules if r.get("type") == "operand_types"]

    @property
    def rules(self) -> list[dict]:
        return list(self._rules)

    @property
    def spec(self) -> dict:
        return dict(self._spec or {})

    def spec_value_ranges(self) -> dict[str, tuple[float, float]]:
        """
        Returns {node_name: (min_val, max_val)} for value_range specs.
        Used by the sampler so generated numbers stay in valid domain bounds.
        """
        result: dict[str, tuple[float, float]] = {}
        for rule in self._rules:
            if rule.get("type") == "value_range":
                result[rule["node"]] = (
                    float(rule.get("min", 1)),
                    float(rule.get("max", 100)),
                )
        return result
