import math
import itertools
from typing import Dict, Tuple, List, Optional

Size = Tuple[int, int, int]

def cbm(size_cm: Size) -> float:
    l, w, h = size_cm
    return (l * w * h) / 1_000_000

def orientations(size: Size) -> List[Size]:
    return list(set(itertools.permutations(size)))

def valid_boxes(boxes: Dict[str, Size]) -> Dict[str, Size]:
    return {k: v for k, v in boxes.items() if all(d > 0 for d in v)}

def dp_best_layer_max_sets(W: int, items, set_names, tie_break_cbm=True):
    """
    单层宽度DP：
    目标：最大化“套数” = min(counts[name] for name in set_names)
    同套数下，若 tie_break_cbm=True 则尽量让cbm更大（更满）
    items: [(name, bw, bcbm)]
    返回: (best_sets, best_counts, width_used, layer_cbm)
    """
    names = list({name for (name, _, _) in items})
    dp = [None for _ in range(W + 1)]
    dp[0] = ({n: 0 for n in names}, 0.0)  # counts, cbm

    for w_used in range(W + 1):
        if dp[w_used] is None:
            continue
        counts, cur_cbm = dp[w_used]
        for (name, bw, bcbm) in items:
            nw = w_used + bw
            if nw <= W:
                new_counts = dict(counts)
                new_counts[name] = new_counts.get(name, 0) + 1
                new_cbm = cur_cbm + bcbm
                if dp[nw] is None:
                    dp[nw] = (new_counts, new_cbm)
                else:
                    old_counts, old_cbm = dp[nw]
                    old_sets = min(old_counts.get(sn, 0) for sn in set_names)
                    new_sets = min(new_counts.get(sn, 0) for sn in set_names)
                    if new_sets > old_sets:
                        dp[nw] = (new_counts, new_cbm)
                    elif new_sets == old_sets and tie_break_cbm and new_cbm > old_cbm:
                        dp[nw] = (new_counts, new_cbm)

    best = None
    for w_used in range(W + 1):
        if dp[w_used] is None:
            continue
        counts, layer_cbm = dp[w_used]
        sets = min(counts.get(sn, 0) for sn in set_names)
        if best is None:
            best = (sets, counts, w_used, layer_cbm)
        else:
            if sets > best[0]:
                best = (sets, counts, w_used, layer_cbm)
            elif sets == best[0] and tie_break_cbm and layer_cbm > best[3]:
                best = (sets, counts, w_used, layer_cbm)

    return best  # (sets, counts, width_used, layer_cbm)

def max_sets_paired_rule_stack(
    container_cm: Size,
    effective_cbm: float,
    boxes_in: Dict[str, Size],
    pair: Tuple[str, str] = ("A", "B"),
    ratio: Tuple[int, int] = (1, 1),
):
    """
    规则堆叠装柜（纸箱很适用）：
    - 自动尝试 seg_len（沿柜长）和 layer_h（层高）
    - 在截面宽度 W 内，用DP最大化“套数”
    - 整柜套数 = 每层套数 * layers * segments，再受 effective_cbm 限制
    """
    L, W, H = container_cm
    boxes = valid_boxes(boxes_in)

    Aname, Bname = pair
    ra, rb = ratio

    if Aname not in boxes or Bname not in boxes:
        return None, f"需要同时提供 {Aname} 和 {Bname} 的尺寸（不能为0）"

    ori_map = {name: orientations(size) for name, size in boxes.items()}

    # seg_len / layer_h 候选
    seg_candidates = set()
    h_candidates = set()
    for name, oris in ori_map.items():
        for (l, w, h) in oris:
            if l <= L and h <= H and w <= W:
                seg_candidates.add(l)
                h_candidates.add(h)

    best_sol = None

    for seg_len in sorted(seg_candidates):
        seg_count = L // seg_len
        if seg_count <= 0:
            continue

        for layer_h in sorted(h_candidates):
            layers = H // layer_h
            if layers <= 0:
                continue

            # 对 A、B 各自找所有匹配 (l=seg_len, h=layer_h) 的可用“宽度版本”
            # 为了让DP可选更多，我们把“同一个箱子的不同宽度朝向”都作为可选item
            items = []
            for name in [Aname, Bname]:
                for (l, w, h) in ori_map[name]:
                    if l == seg_len and h == layer_h and w <= W:
                        items.append((name, w, cbm((l, w, h))))

            # 若某个箱子在这个规则下完全不能放，跳过
            if not any(n == Aname for (n, _, _) in items) or not any(n == Bname for (n, _, _) in items):
                continue

            # 单层DP：最大化“套数”=min(A/ra, B/rb)
            best_layer = dp_best_layer_max_sets(W, items, set_names=[Aname, Bname], tie_break_cbm=True)
            if best_layer is None:
                continue

            layer_sets_raw, layer_counts, width_used, layer_cbm = best_layer

            # 单层可形成的“整套数”（按比例）
            layer_sets = min(layer_counts.get(Aname, 0) // ra, layer_counts.get(Bname, 0) // rb)
            if layer_sets <= 0:
                continue

            # 取整套后，单层实际使用的A/B数量（多余的不算进套内）
            layer_useA = layer_sets * ra
            layer_useB = layer_sets * rb

            # 单层套内CBM（按套内实际用量计算）
            # 这里用平均cbm估算：从items里挑一个“最大cbm”朝向近似（足够用）
            # 更严谨可以追踪每个朝向的使用次数；你要的话我也能加
            cbmA = cbm(boxes[Aname])
            cbmB = cbm(boxes[Bname])
            layer_cbm_sets = layer_useA * cbmA + layer_useB * cbmB

            # 整柜：套数 * layers * segments
            total_sets_geom = layer_sets * layers * seg_count

            # 体积口径限制（按一套体积）
            set_cbm = ra * cbmA + rb * cbmB
            max_sets_by_cbm = math.floor(effective_cbm / set_cbm) if set_cbm > 0 else 0
            total_sets = min(total_sets_geom, max_sets_by_cbm)

            useA = total_sets * ra
            useB = total_sets * rb
            used_cbm = total_sets * set_cbm

            if best_sol is None or total_sets > best_sol["sets"] or (total_sets == best_sol["sets"] and used_cbm > best_sol["used_cbm"]):
                best_sol = {
                    "seg_len": seg_len,
                    "layer_h": layer_h,
                    "segments_total": seg_count,
                    "layers": layers,
                    "width_used_per_layer": width_used,
                    "sets": total_sets,
                    "counts": {Aname: useA, Bname: useB},
                    "used_cbm": used_cbm,
                    "util": used_cbm / effective_cbm if effective_cbm else 0.0,
                    "note": "成套装柜：最大化套数（规则堆叠+自动旋转）"
                }

    if best_sol is None:
        return None, "没有找到可行的规则堆叠方案（可能需要允许分区装/更复杂的3D装箱）"

    return best_sol, "OK"
 
if __name__ == "__main__":
    # Illustrative dimensions in centimetres.
    print(max_sets_paired_rule_stack((1200, 230, 260), 65,
          {"A": (100, 50, 30), "B": (100, 40, 30)}))
