import ast
from pathlib import Path

from pokete.data.maps import maps
from pokete.data.poketes import pokes

NPC_ACTIONS_FILE = (
    Path(__file__).resolve().parents[3]
    / "pokete"
    / "classes"
    / "npcs"
    / "data"
    / "actions.py"
)


def _wild_pokes() -> set[str]:
    """Collects all Poketes that can be encountered in the wild."""
    wild: set[str] = set()
    for map_data in maps.values():
        for key in ("poke_args", "w_poke_args"):
            args = map_data.get(key) or {}
            wild.update(args.get("pokes") or [])
    return wild


def _npc_gifted_pokes() -> set[str]:
    """Collects the Poketes NPCs hand out via Poke('<name>', ...) calls."""
    tree = ast.parse(NPC_ACTIONS_FILE.read_text(encoding="utf-8"))
    gifted: set[str] = set()
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "Poke"
            and node.args
            and isinstance(node.args[0], ast.Constant)
            and isinstance(node.args[0].value, str)
        ):
            gifted.add(node.args[0].value)
    return gifted


def _evolutions() -> dict[str, str]:
    return {
        identifier: data["evolve_poke"]
        for identifier, data in pokes.items()
        if data.get("evolve_poke")
    }


def _reachable_pokes() -> set[str]:
    reachable = _wild_pokes() | _npc_gifted_pokes()
    evolutions = _evolutions()
    changed = True
    while changed:
        changed = False
        for source, target in evolutions.items():
            if source in reachable and target not in reachable:
                reachable.add(target)
                changed = True
    return reachable


def test_every_pokete_is_obtainable():
    all_pokes = {identifier for identifier in pokes if identifier != "__fallback__"}
    assert all_pokes - _reachable_pokes() == set()


def test_map_poke_lists_reference_defined_poketes():
    for map_id, map_data in maps.items():
        for key in ("poke_args", "w_poke_args"):
            args = map_data.get(key) or {}
            for identifier in args.get("pokes") or []:
                assert identifier in pokes, (
                    f"{map_id}.{key} references undefined pokete {identifier!r}"
                )
