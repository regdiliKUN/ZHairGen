# -*- coding: utf-8 -*-
"""
Generates the ZScript source of the ZBrush plugin ZHairGen (mask -> editable
hair strands), Chinese and English, for ZBrush 2025.0.1 and 2022.0.5.

ZScript drops non-ASCII literals, so the .txt is pure ASCII and Chinese text is
built at run time with [StrFromAsc, utf8-byte]. Edit the TEXT / SLIDERS tables,
then run:  python zscript/generate_plugin.py
Output:    build/{zh,en}/{2025,2022}/ZHairGen.txt
ZScript strings are limited to 255 bytes (a Chinese character is 3 bytes).
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

BASE = "C:/ZHairGen/"

# Every slider is an integer slider (fractional ZBrush sliders show values like
# 7.49871). The engine value is ui / scale.
# GROUPS: (key, English title, Chinese title, items); an item is
#   ("s", key, en, zh, default_ui, min, max, scale, en_tip, zh_tip)   slider
#   ("w", key, en, zh, default, en_tip, zh_tip)                        switch
GROUPS = [
    ("dist", "Layout", "数量与分布", [
        ("s", "count", "Strands", "发束数", 120, 1, 3000, 1,
         "Number of strands in the masked area. 1-5 + Fit Mask = a few big strands to refine by hand.",
         "遮罩区里长几根发束。设成 1 到 5 并打开「按遮罩定宽」，就是少量大发片精修。"),
        ("w", "fitw", "Fit Mask", "按遮罩定宽", 0,
         "Each strand is as wide as its share of the mask (Width is ignored).",
         "每根发束的宽度自动等于它分到的那块遮罩宽度（忽略宽度滑条）。"),
        ("s", "spread", "Spread", "散开", 40, 0, 100, 1,
         "Start direction: 0 = straight down, 100 = away from the middle of the mask (like a parting).",
         "起始方向：0 直接往下垂，100 从遮罩区中心往四周散开（类似发旋、分缝）。"),
        ("s", "fan", "Fan Out", "发散", 0, 0, 100, 1,
         "Tips spread away from their neighbours. Use with Clump 0 for loose, airy hair.",
         "发尖彼此分开，越大越蓬松发散。想要发散效果时把「聚拢」调到 0。"),
        ("s", "clump", "Clump", "聚拢", 40, 0, 100, 1,
         "Pull strand tips together into clumps. 0 = no clumping.",
         "把每簇发束的发尖往一起收，0 为不聚拢。"),
        ("s", "clumpsize", "Clump Size", "每簇根数", 8, 1, 50, 1,
         "Strands per clump.", "每一簇包含的发束数。"),
        ("s", "random", "Random", "随机", 25, 0, 100, 1,
         "Random length and direction.", "长度和方向的随机程度。"),
        ("s", "seed", "Seed", "种子", 1, 1, 999, 1,
         "Change for a different random layout.", "换一个数得到不同的随机分布。"),
    ]),
    ("shape", "Shape", "发束形状", [
        ("s", "length", "Length", "长度", 40, 1, 200, 1,
         "Strand length, percent of the SubTool's largest side.", "发束长度，按当前子工具最长边的百分比。"),
        ("s", "width", "Width", "宽度", 20, 1, 200, 10,
         "Strand width, in 0.1 percent of the SubTool's largest side (20 = 2 percent).",
         "发束宽度，单位是子工具最长边的千分之一（20 即 2%）。"),
        ("s", "flat", "Flatness", "扁平度", 45, 5, 100, 100,
         "Thickness / width in percent. 100 = round, small = flat ribbon.", "厚度占宽度的百分比。100 为圆管，越小越扁。"),
        ("s", "tip", "Tip", "发尖", 35, 2, 100, 100,
         "Percent of the length that tapers into the tip.", "从多长的一段开始收成发尖（占长度的百分比）。"),
        ("s", "rootw", "Root Width", "发根宽", 100, 0, 100, 1,
         "Width at the root, percent of the widest point. Low = leaf shape (needs Widest At > 0).",
         "发根宽度占最宽处的百分比。调小得到两头尖的柳叶形（需要「最宽处」大于 0）。"),
        ("s", "peak", "Widest At", "最宽处", 0, 0, 90, 1,
         "Where the strand is widest, percent of the length from the root.", "发束最宽的位置，从发根算起占长度的百分比。"),
    ]),
    ("flow", "Flow", "走向", [
        ("s", "droop", "Gravity", "下垂", 50, 0, 100, 1,
         "How strongly strands fall downwards.", "重力：发束往下垂的程度。"),
        ("s", "lift", "Lift", "立起", 15, 0, 100, 1,
         "0 = lie on the scalp, 100 = stand straight out.", "0 贴着头皮走，100 垂直立起。"),
        ("s", "curl", "Curl", "卷曲", 0, 0, 100, 10,
         "Curl radius in 0.1 strand widths. 0 = straight.", "卷曲半径，单位是十分之一个发束宽度。0 为直发。"),
        ("s", "curlfreq", "Curl Turns", "卷数", 2, 0, 12, 1,
         "Curl turns along a strand.", "每根发束卷几圈。"),
        ("w", "gflip", "Flip Gravity", "重力反向", 0,
         "Use if hair falls upwards.", "如果头发往上飘，打开这个。"),
    ]),
    ("detail", "Strand Detail", "发丝纹理", [
        ("s", "g1n", "Big Grooves", "粗沟条数", 0, 0, 12, 1,
         "Coarse grooves on each broad face of a strand. 0 = off.", "每根发束每个宽面上的粗沟条数。0 为关闭。"),
        ("s", "g1d", "Big Depth", "粗沟深度", 50, 0, 100, 1,
         "Depth of the coarse grooves.", "粗沟的深度。"),
        ("s", "g2n", "Fine Grooves", "细沟条数", 0, 0, 30, 1,
         "Fine grooves on each broad face. 0 = off.", "每个宽面上的细沟条数。0 为关闭。"),
        ("s", "g2d", "Fine Depth", "细沟深度", 30, 0, 100, 1,
         "Depth of the fine grooves.", "细沟的深度。"),
        ("s", "grand", "Detail Random", "纹理随机", 40, 0, 100, 1,
         "How much the grooves wander and vary in depth.", "沟纹的弯曲和深浅变化程度。"),
    ]),
    ("mesh", "Mesh", "网格", [
        ("s", "sides", "Sides", "边数", 6, 3, 12, 1,
         "Vertices around a strand (raised automatically when grooves are on).", "发束截面的边数（开了发丝纹理会自动加密）。"),
        ("s", "segments", "Segments", "段数", 16, 3, 64, 1,
         "Rings along a strand. More = smoother bends.", "每根发束的分段数，越多弯曲越顺。"),
        ("w", "card", "Cards", "发片模式", 0,
         "Flat open strips for games instead of closed solids (no grooves).", "生成游戏用的单面发片（无纹理），而不是可打印的闭合实体。"),
    ]),
]
SLIDERS = [it for g in GROUPS for it in g[3] if it[0] == "s"]
SWITCHES = [it for g in GROUPS for it in g[3] if it[0] == "w"]
SCALE = {it[1]: it[7] for it in SLIDERS}
# order must match hairgen.PARAM_ORDER
PARAM_ORDER = ["count", "length", "width", "flat", "tip", "droop", "lift", "clump",
               "clumpsize", "curl", "curlfreq", "random", "sides", "segments", "seed",
               "card", "gflip", "spread", "fan", "rootw", "peak", "g1n", "g1d", "g2n",
               "g2d", "grand", "fitw"]

TEXT = {
    "L_PAL":   ("ZHairGen", "头发生成"),
    "L_GROW":  ("Grow Hair", "生成头发"),
    "L_REGROW": ("Regrow", "重新生成"),
    "L_UPD":   ("Update Strands", "更新发束"),
    "L_SMO":   ("Smooth Strands", "平滑发束"),
    "L_LOAD":  ("Load Settings", "读取参数"),
    "L_HELP":  ("Manual", "使用说明"),
    "T_GROW":  ("Paint a mask where hair should grow, then press. A new SubTool ZHair_NNN is made.",
                "先在头皮上画遮罩（要长头发的地方），再点这里。会新建一个子工具 ZHair_编号。"),
    "T_REGROW": ("Select a ZHair SubTool: grow it again on the same mask with the current sliders.",
                 "选中 ZHair 子工具：用同一块遮罩和当前滑条重新长一遍（手动修改会丢失）。"),
    "T_UPD":   ("Select a ZHair SubTool after editing it: keeps your shape, applies the Shape, Strand Detail and Mesh settings.",
                "选中改过形状的 ZHair 子工具：保留你调好的走向，套用「发束形状」「发丝纹理」「网格」里的设置。"),
    "T_SMO":   ("Like Update, and also smooths each strand's path.",
                "和更新一样，同时把每根发束的走向抹顺。"),
    "T_LOAD":  ("Put the settings of the selected ZHair SubTool back on the sliders.",
                "把选中的 ZHair 子工具当时用的参数读回滑条。"),
    "T_HELP":  ("Open the manual.", "打开使用说明。"),
    "M_OK":    ("OK", "知道了"),
    "M_EDIT":  ("Turn on Edit mode (T) with a PolyMesh3D first.",
                "请先进入编辑模式（按 T），并选中一个多边形网格。"),
    "M_MISS":  ("ZBrush buttons not found:", "找不到以下 ZBrush 按钮："),
    "M_NOMASK": ("No usable mask. Paint a mask (Ctrl + drag) only where the hair should grow (not the whole SubTool).",
                 "没有可用的遮罩。请按住 Ctrl 在头皮上画出要长头发的区域（不能整个子工具都遮罩）。"),
    "M_NOTHAIR": ("Select a SubTool made by Grow Hair (name ZHair_NNN) first.",
                  "请先选中由「生成头发」做出来的子工具（名字是 ZHair_编号）。"),
    "M_NOSTATE": ("The data of this hair was not found in C:/ZHairGen/state. Use Grow Hair again.",
                  "在 C:/ZHairGen/state 找不到这个头发的数据，请重新「生成头发」。"),
    "M_TOPO":  ("The strand mesh structure changed (subdivision, DynaMesh, ZRemesher, deleted parts). Update needs the original structure: delete the extra levels or use Regrow.",
                "发束网格结构变了（细分、DynaMesh、重新拓扑或删了面）。请删掉细分级别，或改用「重新生成」。"),
    "M_SDIV":  ("This hair SubTool has subdivision levels. Delete them first (Geometry > Del Higher / Del Lower).",
                "这个头发子工具有细分级别，请先删除（几何体 → 删除高级/删除低级）。"),
    "M_NOENG": ("Engine not found. Run install.bat of ZHairGen again.",
                "找不到计算程序，请重新运行 ZHairGen 的 install.bat。"),
    "M_TIME":  ("The engine did not answer. See C:/ZHairGen/log.txt.",
                "计算程序没有响应，请查看 C:/ZHairGen/log.txt。"),
    "M_CRASH": ("The engine failed. See C:/ZHairGen/log.txt.",
                "计算出错，请查看 C:/ZHairGen/log.txt。"),
    "M_IMPF":  ("Import failed. The result is in C:/ZHairGen/out.",
                "导入失败，结果文件在 C:/ZHairGen/out。"),
    "M_WORK":  ("ZHairGen: computing strands ...", "头发生成：正在计算发束……"),
    "M_DONE1": ("Done: ", "完成："),
    "M_DONE2": (" strands. Edit them freely (Move, Gizmo Bend Curve per polygroup), then Update Strands.",
                " 根发束。可随意用移动笔刷、按多边形组的 Gizmo 弯曲曲线调整，再点「更新发束」。"),
    "M_UPDONE": ("Strands updated.", "发束已更新。"),
    "M_LOADED": ("Settings loaded to the sliders.", "参数已读回滑条。"),
}


# 日本語: TEXT のキー + LS_/TS_（スライダー・スイッチの名前と説明）+ LG_（グループ名）
JA = {
    "L_PAL":   "髪生成",
    "L_GROW":  "髪を生成",
    "L_REGROW": "再生成",
    "L_UPD":   "毛束を更新",
    "L_SMO":   "毛束を平滑化",
    "L_LOAD":  "設定を読込",
    "L_HELP":  "説明書",
    "T_GROW":  "頭皮の髪を生やしたい所にマスクを描いてから押します。新しいサブツール ZHair_番号 ができます。",
    "T_REGROW": "ZHair サブツールを選択：同じマスクと現在のスライダーで生成し直します（手作業の変更は消えます）。",
    "T_UPD":   "形を変えた ZHair サブツールを選択：調整した流れを残し、「形状」「毛筋」「メッシュ」の設定を適用します。",
    "T_SMO":   "更新と同じで、さらに各毛束の流れを滑らかにします。",
    "T_LOAD":  "選んだ ZHair サブツールで使った設定をスライダーに戻します。",
    "T_HELP":  "説明書を開きます。",
    "M_OK":    "OK",
    "M_EDIT":  "先に Edit モード（T）にして、ポリメッシュを選んでください。",
    "M_MISS":  "次の ZBrush ボタンが見つかりません：",
    "M_NOMASK": "使えるマスクがありません。Ctrl を押しながら髪を生やす所だけにマスクを描いてください（全体は不可）。",
    "M_NOTHAIR": "先に「髪を生成」で作ったサブツール（名前 ZHair_番号）を選んでください。",
    "M_NOSTATE": "C:/ZHairGen/state にこの髪のデータがありません。もう一度「髪を生成」してください。",
    "M_TOPO":  "毛束メッシュの構造が変わりました（サブディビジョン、DynaMesh、リトポ、面削除）。レベルを削除するか「再生成」を使ってください。",
    "M_SDIV":  "この髪サブツールにはサブディビジョンレベルがあります。先に削除してください（Geometry → Del Higher / Del Lower）。",
    "M_NOENG": "計算プログラムが見つかりません。ZHairGen の install.bat を再実行してください。",
    "M_TIME":  "計算プログラムが応答しません。C:/ZHairGen/log.txt を見てください。",
    "M_CRASH": "計算でエラーが出ました。C:/ZHairGen/log.txt を見てください。",
    "M_IMPF":  "インポートに失敗しました。結果ファイルは C:/ZHairGen/out にあります。",
    "M_WORK":  "髪生成：毛束を計算中…",
    "M_DONE1": "完了：",
    "M_DONE2": " 本の毛束。Move ブラシやポリグループごとの Gizmo Bend Curve で自由に調整し、「毛束を更新」を押します。",
    "M_UPDONE": "毛束を更新しました。",
    "M_LOADED": "設定をスライダーに戻しました。",
    # groups
    "LG_dist":   "数と配置",
    "LG_shape":  "毛束の形状",
    "LG_flow":   "流れ",
    "LG_detail": "毛筋",
    "LG_mesh":   "メッシュ",
    # sliders / switches
    "LS_count": "毛束数",
    "TS_count": "マスク内に生やす毛束の本数。1〜5 にして「マスク幅」をオンにすると、少数の大きな毛束を手で仕上げられます。",
    "LS_fitw": "マスク幅",
    "TS_fitw": "各毛束の幅を、割り当てられたマスクの幅に自動で合わせます（幅スライダーは無視）。",
    "LS_spread": "広がり",
    "TS_spread": "出だしの向き：0 = 真下に垂れる、100 = マスク中心から外へ広がる（つむじ・分け目風）。",
    "LS_fan": "毛先散り",
    "TS_fan": "毛先同士を離します。大きいほどふんわり。散らしたい時は「束ね」を 0 に。",
    "LS_clump": "束ね",
    "TS_clump": "房ごとに毛先を寄せます。0 = 束ねない。",
    "LS_clumpsize": "房の本数",
    "TS_clumpsize": "1 房に含まれる毛束の本数。",
    "LS_random": "ランダム",
    "TS_random": "長さと向きのばらつき。",
    "LS_seed": "シード",
    "TS_seed": "数を変えると別のランダム配置になります。",
    "LS_length": "長さ",
    "TS_length": "毛束の長さ。サブツールの最長辺に対する割合（%）。",
    "LS_width": "幅",
    "TS_width": "毛束の幅。単位はサブツール最長辺の 1/1000（20 = 2%）。",
    "LS_flat": "平たさ",
    "TS_flat": "厚さ / 幅（%）。100 = 丸い管、小さいほど平たいリボン。",
    "LS_tip": "毛先",
    "TS_tip": "長さの何 % を毛先として細くするか。",
    "LS_rootw": "根元の幅",
    "TS_rootw": "最も太い所に対する根元の幅（%）。小さくすると両端が細い柳葉形（「最大幅位置」> 0 が必要）。",
    "LS_peak": "最大幅位置",
    "TS_peak": "毛束が最も太くなる位置。根元からの長さの割合（%）。",
    "LS_droop": "重力",
    "TS_droop": "毛束が下に垂れる強さ。",
    "LS_lift": "立ち上がり",
    "TS_lift": "0 = 頭皮に沿う、100 = 垂直に立つ。",
    "LS_curl": "カール",
    "TS_curl": "カール半径。単位は毛束幅の 1/10。0 = ストレート。",
    "LS_curlfreq": "巻き数",
    "TS_curlfreq": "1 本の毛束が何回巻くか。",
    "LS_gflip": "重力反転",
    "TS_gflip": "髪が上に流れる時はオンにします。",
    "LS_g1n": "太溝の数",
    "TS_g1n": "各毛束の広い面ごとの太い溝の本数。0 = オフ。",
    "LS_g1d": "太溝の深さ",
    "TS_g1d": "太い溝の深さ。",
    "LS_g2n": "細溝の数",
    "TS_g2n": "広い面ごとの細い溝の本数。0 = オフ。",
    "LS_g2d": "細溝の深さ",
    "TS_g2d": "細い溝の深さ。",
    "LS_grand": "毛筋ランダム",
    "TS_grand": "溝の曲がりと深さのばらつき。",
    "LS_sides": "辺数",
    "TS_sides": "毛束断面の頂点数（毛筋をオンにすると自動で増えます）。",
    "LS_segments": "分割数",
    "TS_segments": "毛束の長さ方向の分割数。多いほど曲がりが滑らか。",
    "LS_card": "ヘアカード",
    "TS_card": "印刷用の閉じたソリッドではなく、ゲーム用の片面ヘアカード（毛筋なし）を作ります。",
}


def strmerge_chain(var, text):
    """Chinese text -> lines [VarSet,var,[StrMerge,...]] with <= 10 args per StrMerge."""
    bs = list(text.encode("utf-8"))
    lines = []
    first = True
    i = 0
    while i < len(bs) or first:
        if first:
            chunk = bs[i:i + 10]
            i += 10
            parts = ",".join("[StrFromAsc,%d]" % b for b in chunk)
            lines.append("[VarSet,%s,[StrMerge,%s]]" % (var, parts if parts else '""'))
            first = False
        else:
            chunk = bs[i:i + 9]
            i += 9
            parts = ",".join("[StrFromAsc,%d]" % b for b in chunk)
            lines.append("[VarSet,%s,[StrMerge,#%s,%s]]" % (var, var, parts))
    return lines


def set_text(var, en, zh, lang):
    if lang == "ja":
        zh = JA[var]
        if zh.isascii():
            return ['[VarSet,%s,"%s"]' % (var, zh)]
    if lang == "en":
        en.encode("ascii")
        assert '"' not in en and len(en) < 250, var
        return ['[VarSet,%s,"%s"]' % (var, en)]
    assert len(zh.encode("utf-8")) < 250, (var, len(zh.encode("utf-8")))
    return strmerge_chain(var, zh)


def build(ver, lang):
    out = []
    w = out.append
    w("// ZHairGen - grow editable hair strands from a mask, update them after editing.")
    w("// GENERATED by zscript/generate_plugin.py - edit the generator, not this file.")
    w("// Pure ASCII; Chinese text is built with StrFromAsc at run time.")
    w("// Engine: %sengine/ZHairGenEngine.exe reads job.txt, writes report.txt." % BASE)
    w("[IConfig,%s]" % ver)
    nums = ["HGIDX", "HGRES", "HGN", "HGI", "HGST", "HGVC", "HGOFF", "HGLEN", "HGANS", "HGAFULL",
            "HGAVIS", "HGCNT", "HGPI", "HGNUM", "HGNEG", "HGFRAC", "HGDIV", "HGCI", "HGCH",
            "HGOK", "HGMISS", "HGTRY", "HGMODE", "HGNEWIDX"]
    for n in nums:
        w("[VarDef,%s,0]" % n)
    w("[VarDef,HGSTAT(256)]")
    strs = ["HGPAL", "HGMSG", "HGNL", "HGLINE", "HGNAME", "HGTMP", "HGRNAME", "HGCODE", "HGTXT",
            "HGMISSTXT", "HGOUT", "HGINFO", "HGB1", "HGB2", "HGB3", "HGB4", "HGB5", "HGB6"]
    for s in strs:
        w('[VarDef,%s,""]' % s)
    w('[VarDef,HGBASE,"%s"]' % BASE)
    w('[VarDef,HGENG,"%sengine/ZHairGenEngine.exe"]' % BASE)
    w('[VarDef,HGJOB,"%sjob.txt"]' % BASE)
    w('[VarDef,HGREP,"%sreport.txt"]' % BASE)
    w('[VarDef,HGSCALP,"%stmp/scalp.obj"]' % BASE)
    w('[VarDef,HGMASK,"%stmp/mask.obj"]' % BASE)
    w('[VarDef,HGHAIR,"%stmp/hair.obj"]' % BASE)
    # slider label + path variables
    for it in SLIDERS + SWITCHES:
        w('[VarDef,LS_%s,""]' % it[1])
        w('[VarDef,TS_%s,""]' % it[1])
        w('[VarDef,PS_%s,""]' % it[1])
    for g in GROUPS:
        w('[VarDef,LG_%s,""]' % g[0])
        w('[VarDef,PG_%s,""]' % g[0])
    for k in TEXT:
        w('[VarDef,%s,""]' % k)
    w("")
    w("// labels and tips are needed at load time")
    for k, (en, zh) in TEXT.items():
        if k[:2] in ("L_", "T_"):
            out.extend(set_text(k, en, zh, lang))
    for it in SLIDERS + SWITCHES:
        key, en, zh, ten, tzh = it[1], it[2], it[3], it[-2], it[-1]
        out.extend(set_text("LS_" + key, en, zh, lang))
        out.extend(set_text("TS_" + key, ten, tzh, lang))
    for g in GROUPS:
        out.extend(set_text("LG_" + g[0], g[1], g[2], lang))
    w("")
    w("[RoutineDef,HGInitStrings,")
    for k, (en, zh) in TEXT.items():
        if k.startswith("M_"):
            for line in set_text(k, en, zh, lang):
                w("  " + line)
    w("]")
    w("")
    # job writer: every slider/switch value
    w("[RoutineDef,HGWriteParams,")
    for it in SLIDERS + SWITCHES:
        key = it[1]
        sc = SCALE.get(key, 1)
        if sc == 1:
            w('  [VarSet,HGLINE,[StrMerge,"%s=",[IGet,#PS_%s]]][RoutineCall,HGAdd]' % (key, key))
        else:  # StrMerge does not evaluate (a/b): compute into a variable first
            w('  [VarSet,HGNUM,([IGet,#PS_%s]/%d)][VarSet,HGLINE,[StrMerge,"%s=",#HGNUM]][RoutineCall,HGAdd]'
              % (key, sc, key))
    w("]")
    w("")
    # settings reader: one fixed-width line per value
    w("[RoutineDef,HGReadParams,")
    w("  [MemDelete,HGPM]")
    w("  [MemCreateFromFile,HGPM,#HGTMP]")
    for i, key in enumerate(PARAM_ORDER):
        w('  [VarSet,HGTXT,""][MemReadString,HGPM,HGTXT,%d,1][RoutineCall,HGParse][ISet,#PS_%s,%s]'
          % (i * 13, key, "HGNUM" if SCALE.get(key, 1) == 1 else "(HGNUM*%d)" % SCALE[key]))
    w("  [MemDelete,HGPM]")
    w("]")
    w("")
    body = BODY
    w(body)
    # UI
    w("[VarSet,HGPAL,[StrMerge,\"ZPlugin:\",#L_PAL]]")
    for g in GROUPS:
        w('[VarSet,PG_%s,[StrMerge,#HGPAL,":",#LG_%s]]' % (g[0], g[0]))
        for it in g[3]:
            w('[VarSet,PS_%s,[StrMerge,#PG_%s,":",#LS_%s]]' % (it[1], g[0], it[1]))
    for i, k in enumerate(["L_GROW", "L_REGROW", "L_UPD", "L_SMO", "L_LOAD", "L_HELP"]):
        w('[VarSet,HGB%d,[StrMerge,#HGPAL,":",#%s]]' % (i + 1, k))
    w("[ISubPalette,#HGPAL]")
    buttons = [("HGB1", "T_GROW", "[RoutineCall,HGGrow]", 1),
               ("HGB2", "T_REGROW", "[VarSet,HGMODE,3][RoutineCall,HGEditHair]", 0.5),
               ("HGB3", "T_UPD", "[VarSet,HGMODE,1][RoutineCall,HGEditHair]", 0.5),
               ("HGB4", "T_SMO", "[VarSet,HGMODE,2][RoutineCall,HGEditHair]", 0.5),
               ("HGB5", "T_LOAD", "[RoutineCall,HGLoad]", 0.5)]
    for var, tip, cmd, width in buttons:
        w("[IButton,#%s,#%s," % (var, tip))
        w("  [IShowActions,0]")
        w("  [IConfig,%s]" % ver)
        w("  " + cmd)
        w(",,%s,,,]" % width)
    w("[IButton,#HGB6,#T_HELP,")
    w('  [ShellExecute,[StrMerge,#HGBASE,"docs/manual.html"]]')
    w(",,1,,,]")
    # one collapsible sub-palette per group, two controls per row
    for g in GROUPS:
        w("[ISubPalette,#PG_%s]" % g[0])
        items = g[3]
        for j, it in enumerate(items):
            width = 1 if (j == len(items) - 1 and len(items) % 2 == 1) else 0.5
            if it[0] == "s":
                _, key, en, zh, d, lo, hi, sc = it[:8]
                w("[ISlider,#PS_%s,%s,1,%s,%s,#TS_%s,,0,%s,]" % (key, d, lo, hi, key, width))
            else:
                _, key, en, zh, d = it[:5]
                w("[ISwitch,#PS_%s,%d,#TS_%s,,,,%s,]" % (key, d, key, width))
    return "\n".join(out) + "\n"


BODY = r'''
// ------------------------------------------------------------------ helpers
[RoutineDef,HGNote,
  [NoteIButton,#M_OK,,,,,,,,,0xffffff,,,]
  [VarSet,HGANS,[Note,#HGMSG,,,0x1f1f1f,,600,,,,,,]]
]

// append HGLINE + LF to memory block HGJM at HGOFF
[RoutineDef,HGAdd,
  [VarSet,HGLEN,[StrLength,#HGLINE]]
  [MemWriteString,HGJM,#HGLINE,HGOFF,0]
  [VarSet,HGOFF,(HGOFF+HGLEN)]
  [MemWriteString,HGJM,[StrFromAsc,10],HGOFF,0]
  [VarSet,HGOFF,(HGOFF+1)]
]

[RoutineDef,HGJobStart,
  [MemDelete,HGJM]
  [MemCreate,HGJM,8192,0]
  [VarSet,HGOFF,0]
]

[RoutineDef,HGJobSave,
  [VarSet,HGLINE,"end=1"]
  [RoutineCall,HGAdd]
  [MemResize,HGJM,HGOFF]
  [If,[FileExists,#HGJOB],[FileDelete,#HGJOB]]
  [MemSaveToFile,HGJM,#HGJOB,1]
  [MemDelete,HGJM]
]

// number parser for HGTXT -> HGNUM (digits, one '.', leading '-').
// No StrAsc in ZScript: a digit's value is its position in "0123456789".
[RoutineDef,HGParse,
  [VarSet,HGNUM,0][VarSet,HGNEG,0][VarSet,HGFRAC,0][VarSet,HGDIV,1]
  [VarSet,HGLEN,[StrLength,#HGTXT]]
  [VarSet,HGCI,0]
  [Loop,HGLEN,
    [VarSet,HGINFO,[StrExtract,#HGTXT,HGCI,HGCI]]
    [VarSet,HGCH,[StrFind,#HGINFO,"0123456789"]]
    [If,([StrFind,"-",#HGINFO]=0),[VarSet,HGNEG,1]]
    [If,([StrFind,".",#HGINFO]=0),[VarSet,HGFRAC,1]]
    [If,(HGCH>=0),
      [If,(HGFRAC=1),
        [VarSet,HGDIV,(HGDIV*10)]
        [VarSet,HGNUM,(HGNUM+(HGCH/HGDIV))]
      ,
        [VarSet,HGNUM,((HGNUM*10)+HGCH)]
      ]
    ]
    [VarInc,HGCI]
  ]
  [If,(HGNEG=1),[VarSet,HGNUM,(0-HGNUM)]]
]

// name of the selected SubTool without the trailing dot -> HGNAME
[RoutineDef,HGGetName,
  [VarSet,HGNAME,[IGetTitle,"Tool:ItemInfo"]]
  [VarSet,HGLEN,[StrLength,#HGNAME]]
  [If,(HGLEN>1),
    [VarSet,HGTMP,[StrExtract,#HGNAME,(HGLEN-1),(HGLEN-1)]]
    [If,([StrFind,".",#HGTMP]=0),[VarSet,HGNAME,[StrExtract,#HGNAME,0,(HGLEN-2)]]]
  ]
]

// HGRES=1 when Edit mode is on with a PolyMesh3D and the buttons exist
[RoutineDef,HGPreflight,
  [RoutineCall,HGInitStrings]
  [VarSet,HGNL,[StrFromAsc,10]]
  [VarSet,HGRES,0]
  [If,([IGet,"Transform:Edit"]=0)||([GetPolyMesh3DArea]<=0),
    [VarSet,HGMSG,#M_EDIT][RoutineCall,HGNote]
  ,
    [VarSet,HGMISS,0]
    [VarSet,HGMISSTXT,""]
    [If,[IExists,"Tool:SubTool:Duplicate"],,[VarInc,HGMISS][VarSet,HGMISSTXT,[StrMerge,#HGMISSTXT," Duplicate"]]]
    [If,[IExists,"Tool:Export"],,[VarInc,HGMISS][VarSet,HGMISSTXT,[StrMerge,#HGMISSTXT," Export"]]]
    [If,[IExists,"Tool:Import"],,[VarInc,HGMISS][VarSet,HGMISSTXT,[StrMerge,#HGMISSTXT," Import"]]]
    [If,[IExists,"Tool:Visibility:HidePt"],,[VarInc,HGMISS][VarSet,HGMISSTXT,[StrMerge,#HGMISSTXT," HidePt"]]]
    [If,[IExists,"Tool:Visibility:ShowPt"],,[VarInc,HGMISS][VarSet,HGMISSTXT,[StrMerge,#HGMISSTXT," ShowPt"]]]
    [If,[IExists,"Tool:Masking:MaskAll"],,[VarInc,HGMISS][VarSet,HGMISSTXT,[StrMerge,#HGMISSTXT," MaskAll"]]]
    [If,(HGMISS>0),
      [VarSet,HGMSG,[StrMerge,#M_MISS,#HGMISSTXT]][RoutineCall,HGNote]
    ,
      [If,[FileExists,#HGENG],
        [VarSet,HGRES,1]
      ,
        [VarSet,HGMSG,#M_NOENG][RoutineCall,HGNote]
      ]
    ]
  ]
]

// OBJ export writes every visible SubTool: show only HGIDX, export to HGOUT, restore
[RoutineDef,HGExportSolo,
  [VarSet,HGVC,[SubToolGetCount]]
  [If,(HGVC>256),[VarSet,HGVC,256]]
  [VarSet,HGI,0]
  [Loop,HGVC,
    [VarSet,HGSTAT(HGI),[SubToolGetStatus,HGI]]
    [VarInc,HGI]
  ]
  [VarSet,HGI,0]
  [Loop,HGVC,
    [VarSet,HGST,HGSTAT(HGI)]
    [If,(HGI=HGIDX),
      [If,((HGST&1)=0),[SubToolSetStatus,HGI,(HGST+1)]]
    ,
      [If,((HGST&1)=1),[SubToolSetStatus,HGI,(HGST-1)]]
    ]
    [VarInc,HGI]
  ]
  [SubToolSelect,HGIDX]
  [If,[IExists,"Tool:Export:QUD"],[ISet,"Tool:Export:QUD",1]]
  [If,[IExists,"Tool:Export:TRI"],[ISet,"Tool:Export:TRI",0]]
  [If,[IExists,"Tool:Export:MRG"],[ISet,"Tool:Export:MRG",0]]
  [If,[IExists,"Tool:Export:GRP"],[ISet,"Tool:Export:GRP",0]]
  [If,[FileExists,#HGOUT],[FileDelete,#HGOUT]]
  [FileNameSetNext,#HGOUT]
  [IPress,"Tool:Export"]
]

[RoutineDef,HGRestoreVis,
  [VarSet,HGI,0]
  [Loop,HGVC,
    [SubToolSetStatus,HGI,HGSTAT(HGI)]
    [VarInc,HGI]
  ]
]

// run the engine on job.txt; HGOK=1 and HGRNAME on success, HGCODE otherwise
[RoutineDef,HGRun,
  [VarSet,HGOK,0]
  [VarSet,HGCODE,"TIMEOUT"]
  [VarSet,HGRNAME,""]
  [If,[FileExists,#HGREP],[FileDelete,#HGREP]]
  [NoteBar,#M_WORK,0.5]
  [ShellExecute,#HGENG]
  [Loop,600,
    [If,[FileExists,#HGREP],[LoopExit],[Delay,0.5]]
  ]
  [NoteBar,"",1]
  [If,[FileExists,#HGREP],
    [VarSet,HGLINE,""]
    [MemDelete,HGRM]
    [MemCreateFromFile,HGRM,#HGREP]
    [MemReadString,HGRM,HGLINE,0,1]
    [MemDelete,HGRM]
    [If,([StrFind,"HG_OK ",#HGLINE]=0),
      [VarSet,HGOK,1]
      [VarSet,HGRNAME,[StrExtract,#HGLINE,6,14]]
    ,
      [VarSet,HGLEN,[StrLength,#HGLINE]]
      [VarSet,HGCODE,[StrExtract,#HGLINE,6,(HGLEN-1)]]
    ]
  ]
]

[RoutineDef,HGShowError,
  [VarSet,HGMSG,[StrMerge,#M_CRASH," (",#HGCODE,")"]]
  [If,([StrFind,"NOMASK",#HGCODE]=0),[VarSet,HGMSG,#M_NOMASK]]
  [If,([StrFind,"NOTHAIR",#HGCODE]=0),[VarSet,HGMSG,#M_NOTHAIR]]
  [If,([StrFind,"NOSTATE",#HGCODE]=0),[VarSet,HGMSG,#M_NOSTATE]]
  [If,([StrFind,"TOPO",#HGCODE]=0),[VarSet,HGMSG,#M_TOPO]]
  [If,([StrFind,"TIMEOUT",#HGCODE]=0),[VarSet,HGMSG,#M_TIME]]
  [RoutineCall,HGNote]
]

// import HGOUT into the selected SubTool (it takes the file name as its name)
[RoutineDef,HGImport,
  [If,[IExists,"Tool:Import:Tri2Quad"],[ISet,"Tool:Import:Tri2Quad",0]]
  [If,[IExists,"Tool:Import:Weld"],[ISet,"Tool:Import:Weld",0]]
  [FileNameSetNext,#HGOUT]
  [IPress,"Tool:Import"]
]

// ------------------------------------------------------------------ Grow
[RoutineDef,HGGrow,
  [RoutineCall,HGPreflight]
  [If,(HGRES=1),
    [VarSet,HGIDX,[SubToolGetActiveIndex]]
    [If,([SubToolGetCount]>256),[VarSet,HGRES,0]]
  ]
  [If,(HGRES=1),
    [VarSet,HGAFULL,[GetPolyMesh3DArea]]
    // whole scalp, for collisions
    [VarSet,HGOUT,#HGSCALP]
    [RoutineCall,HGExportSolo]
    // masked part only: HidePt hides what is not masked
    [IPress,"Tool:Visibility:HidePt"]
    [IUpdate,2,1]
    [VarSet,HGAVIS,[GetPolyMesh3DArea]]
    [If,(HGAVIS<=0)||(HGAVIS>=(HGAFULL*0.9999)),
      [VarSet,HGRES,0]
    ,
      [VarSet,HGOUT,#HGMASK]
      [If,[FileExists,#HGOUT],[FileDelete,#HGOUT]]
      [FileNameSetNext,#HGOUT]
      [IPress,"Tool:Export"]
      // HidePt drops the mask: mask the visible part, then show the rest again
      [IPress,"Tool:Masking:MaskAll"]
    ]
    [IPress,"Tool:Visibility:ShowPt"]
    [RoutineCall,HGRestoreVis]
    [SubToolSelect,HGIDX]
    [If,(HGRES=0),
      [VarSet,HGMSG,#M_NOMASK][RoutineCall,HGNote]
    ]
  ]
  [If,(HGRES=1),
    [RoutineCall,HGJobStart]
    [VarSet,HGLINE,"mode=grow"][RoutineCall,HGAdd]
    [VarSet,HGLINE,[StrMerge,"scalp=",#HGSCALP]][RoutineCall,HGAdd]
    [VarSet,HGLINE,[StrMerge,"mask=",#HGMASK]][RoutineCall,HGAdd]
    [RoutineCall,HGWriteParams]
    [RoutineCall,HGJobSave]
    [RoutineCall,HGRun]
    [If,(HGOK=0),
      [RoutineCall,HGShowError]
    ,
      [VarSet,HGOUT,[StrMerge,#HGBASE,"out/",#HGRNAME,".obj"]]
      [VarSet,HGCNT,[SubToolGetCount]]
      [IPress,"Tool:SubTool:Duplicate"]
      [If,([SubToolGetCount]=(HGCNT+1)),
        [VarSet,HGNEWIDX,(HGIDX+1)]
        [SubToolSelect,HGNEWIDX]
        [If,([IGetMax,"Tool:Geometry:SDiv"]>1),
          [ISet,"Tool:Geometry:SDiv",1]
          [IPress,"Tool:Geometry:Del Higher"]
        ]
        [If,[IExists,"Tool:Masking:Clear"],[IPress,"Tool:Masking:Clear"]]
        [RoutineCall,HGImport]
        [RoutineCall,HGGetName]
        [If,([StrFind,"ZHair_",#HGNAME]=0),
          [VarSet,HGLINE,""]
          [MemDelete,HGRM]
          [MemCreateFromFile,HGRM,#HGREP]
          [MemReadString,HGRM,HGLINE,([StrLength,#HGRNAME]+7),1]
          [MemDelete,HGRM]
          [VarSet,HGMSG,[StrMerge,#M_DONE1,#HGRNAME,#HGNL,#HGLINE,#HGNL,#M_DONE2]]
          [RoutineCall,HGNote]
        ,
          [VarSet,HGMSG,#M_IMPF][RoutineCall,HGNote]
        ]
      ,
        [VarSet,HGMSG,#M_IMPF][RoutineCall,HGNote]
      ]
    ]
  ]
]

// ------------------------------------------------------- Update / Smooth / Regrow
// HGMODE 1 update, 2 smooth, 3 regrow
[RoutineDef,HGEditHair,
  [RoutineCall,HGPreflight]
  [If,(HGRES=1),
    [RoutineCall,HGGetName]
    [If,([StrFind,"ZHair_",#HGNAME]!=0),
      [VarSet,HGMSG,#M_NOTHAIR][RoutineCall,HGNote]
      [VarSet,HGRES,0]
    ]
  ]
  [If,(HGRES=1)&&(HGMODE<3),
    [If,([IGetMax,"Tool:Geometry:SDiv"]>1),
      [VarSet,HGMSG,#M_SDIV][RoutineCall,HGNote]
      [VarSet,HGRES,0]
    ]
  ]
  [If,(HGRES=1),
    [VarSet,HGIDX,[SubToolGetActiveIndex]]
    [RoutineCall,HGJobStart]
    [If,(HGMODE=1),[VarSet,HGLINE,"mode=update"]]
    [If,(HGMODE=2),[VarSet,HGLINE,"mode=smooth"]]
    [If,(HGMODE=3),[VarSet,HGLINE,"mode=regrow"]]
    [RoutineCall,HGAdd]
    [VarSet,HGLINE,[StrMerge,"name=",#HGNAME]][RoutineCall,HGAdd]
    [If,(HGMODE<3),
      [VarSet,HGOUT,#HGHAIR]
      [RoutineCall,HGExportSolo]
      [RoutineCall,HGRestoreVis]
      [SubToolSelect,HGIDX]
      [VarSet,HGLINE,[StrMerge,"hair=",#HGHAIR]][RoutineCall,HGAdd]
    ]
    [RoutineCall,HGWriteParams]
    [RoutineCall,HGJobSave]
    [RoutineCall,HGRun]
    [If,(HGOK=0),
      [RoutineCall,HGShowError]
    ,
      [VarSet,HGOUT,[StrMerge,#HGBASE,"out/",#HGRNAME,".obj"]]
      [SubToolSelect,HGIDX]
      // Regrow changes the topology: importing onto subdivision levels breaks it
      [If,([IGetMax,"Tool:Geometry:SDiv"]>1),
        [ISet,"Tool:Geometry:SDiv",1]
        [IPress,"Tool:Geometry:Del Higher"]
      ]
      [RoutineCall,HGImport]
      [NoteBar,#M_UPDONE,1]
    ]
  ]
]

// ------------------------------------------------------------------ Load
[RoutineDef,HGLoad,
  [RoutineCall,HGPreflight]
  [If,(HGRES=1),
    [RoutineCall,HGGetName]
    [VarSet,HGTMP,[StrMerge,#HGBASE,"state/",[StrExtract,#HGNAME,0,8],"_params.txt"]]
    [If,([StrFind,"ZHair_",#HGNAME]=0)&&[FileExists,#HGTMP],
      [RoutineCall,HGReadParams]
      [NoteBar,#M_LOADED,1]
    ,
      [VarSet,HGMSG,#M_NOTHAIR][RoutineCall,HGNote]
    ]
  ]
]
'''


def main():
    for lang in ("zh", "en", "ja"):
        for ver in ("2025", "2022"):
            d = os.path.join(ROOT, "build", lang, ver)
            os.makedirs(d, exist_ok=True)
            txt = build(ver, lang)
            txt.encode("ascii")
            with open(os.path.join(d, "ZHairGen.txt"), "w", encoding="ascii", newline="\r\n") as f:
                f.write(txt)
            print("written", lang, ver, len(txt), "bytes")


if __name__ == "__main__":
    main()
