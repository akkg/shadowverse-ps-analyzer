import itertools
import numpy as np
import pandas as pd
import streamlit as st

# 1. ページ基本設定
st.set_page_config(
    page_title="シャドバ PSルール 選出アナライザー",
    page_icon="⚔️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 2. カスタムCSSでデザインを整える（カードデザイン・ヘッダー装飾）
st.markdown(
    """
    <style>
    /* メインタイトルのグラデーション化 */
    .main-title {
        font-size: 2.2rem;
        font-weight: 800;
        background: linear-gradient(45deg, #4B6CB7, #182848);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.5rem;
    }
    /* カードスタイルのカスタマイズ */
    .stCard {
        border-radius: 10px;
        padding: 15px;
        background-color: #f8f9fa;
        border: 1px solid #e9ecef;
    }
    </style>
""",
    unsafe_allow_html=True,
)

CLASSES = [
    "エルフ",
    "ロイヤル",
    "ウィッチ",
    "ドラゴン",
    "ネクロ",
    "ヴァンパイア",
    "ビショップ",
]


# 210通りの組合せ生成関数（キャッシュ化）
@st.cache_data
def generate_210_allocations(classes):
    allocations = []
    for p1 in itertools.combinations(classes, 3):
        rem1 = [c for c in classes if c not in p1]
        for p2 in itertools.combinations(rem1, 2):
            p3 = tuple(c for c in rem1 if c not in p2)
            allocations.append({"P1": p1, "P2": p2, "P3": p3})
    return allocations


allocations = generate_210_allocations(CLASSES)


def evaluate_matchup(my_alloc, opp_alloc, matrix):
    total_win_rate = 0.0
    for p_key in ["P1", "P2", "P3"]:
        my_decks = my_alloc[p_key]
        opp_decks = opp_alloc[p_key]
        match_rates = [
            matrix.loc[m, o] / 100.0 for m in my_decks for o in opp_decks
        ]
        total_win_rate += np.mean(match_rates)
    return total_win_rate / 3.0


# --- セッション状態の初期化 ---
if "matchup_df" not in st.session_state:
    np.random.seed(42)
    init_data = 50 + np.round(np.random.uniform(-12, 12, (7, 7)), 1)
    df_init = pd.DataFrame(init_data, index=CLASSES, columns=CLASSES)
    for c in CLASSES:
        df_init.loc[c, c] = 50.0
    st.session_state.matchup_df = df_init


# --- ヘッダー領域 ---
st.markdown(
    '<div class="main-title">⚔️ Shadowverse PS Rule Selector</div>',
    unsafe_allow_html=True,
)
st.caption(
    "Shadowverse Premier Series (PSルール) 向け クラス割り当て＆選出最適化ツール"
)
st.divider()

# --- サイドバー：相手チームの選出設定 ---
with st.sidebar:
    st.header("🎯 相手の構成指定")
    st.write("相手が提出した（予想される）3人の割り当てを設定します。")

    opp_p1 = st.multiselect(
        "P1 担当 (3クラス)", CLASSES, default=CLASSES[0:3], max_selections=3
    )

    rem_p2 = [c for c in CLASSES if c not in opp_p1]
    opp_p2 = st.multiselect(
        "P2 担当 (2クラス)",
        rem_p2,
        default=[c for c in CLASSES[3:5] if c in rem_p2],
        max_selections=2,
    )

    rem_p3 = [c for c in rem_p2 if c not in opp_p2]
    opp_p3 = st.multiselect(
        "P3 担当 (2クラス)", rem_p3, default=rem_p3, max_selections=2
    )

    valid_opp = len(opp_p1) == 3 and len(opp_p2) == 2 and len(opp_p3) == 2

    if valid_opp:
        st.success("✅ 7クラスの分配完了")
    else:
        st.error("⚠️ 3・2・2 になるようクラスを選択してください")


# --- メインコンテンツ（タブ構造でスッキリ整理） ---
tab1, tab2 = st.tabs(["⚔️ 選出シミュレーション", "📊 環境相性表の設定"])

# ==========================================
# タブ 1: シミュレーション画面
# ==========================================
with tab1:
    if not valid_opp:
        st.info("👈 サイドバーで相手チームのクラス割り当て（3・2・2）を完成させてください。")
    else:
        opp_alloc = {
            "P1": tuple(opp_p1),
            "P2": tuple(opp_p2),
            "P3": tuple(opp_p3),
        }

        # 1. 相手の構成確認カード
        with st.container(border=True):
            st.subheader("👥 想定される相手のチーム構成")
            c1, c2, c3 = st.columns(3)
            c1.metric("相手 P1 (3枠)", " / ".join(opp_p1))
            c2.metric("相手 P2 (2枠)", " / ".join(opp_p2))
            c3.metric("相手 P3 (2枠)", " / ".join(opp_p3))

        st.write("")

        # 2. 計算実行ボタンと結果表示
        if st.button("🚀 最適なカウンター選出を計算", type="primary", use_container_width=True):
            results = []
            for my_alloc in allocations:
                score = evaluate_matchup(
                    my_alloc, opp_alloc, st.session_state.matchup_df
                )
                results.append((score, my_alloc))

            results.sort(key=lambda x: x[0], reverse=True)

            st.subheader("🏆 自チームの推奨クラス割り当て TOP 3")

            for rank, (score, alloc) in enumerate(results[:3], 1):
                # ランクごとの見出し色・枠線設定
                expanded = rank == 1
                badge = ["🥇 第1位 (推奨)", "🥈 第2位", "🥉 第3位"][rank - 1]

                with st.expander(
                    f"{badge} — 勝率期待値: {score:.1%}", expanded=expanded
                ):
                    rc1, rc2, rc3 = st.columns(3)

                    with rc1:
                        st.markdown("**自チーム P1**")
                        for c in alloc["P1"]:
                            st.badge(c)

                    with rc2:
                        st.markdown("**自チーム P2**")
                        for c in alloc["P2"]:
                            st.badge(c)

                    with rc3:
                        st.markdown("**自チーム P3**")
                        for c in alloc["P3"]:
                            st.badge(c)


# ==========================================
# タブ 2: 相性表の編集画面
# ==========================================
with tab2:
    st.subheader("📊 環境マトリクス (勝率データ %)")
    st.write(
        "行（縦軸）が**自分の使用クラス**、列（横軸）が**相手の使用クラス**に対する勝率 (%) です。"
    )

    edited_df = st.data_editor(
        st.session_state.matchup_df,
        use_container_width=True,
        height=300,
    )

    # 編集結果をセッションに反映
    st.session_state.matchup_df = edited_df

    col_btn1, col_btn2 = st.columns([1, 4])
    with col_btn1:
        if st.button("🔄 勝率をリセット"):
            st.session_state.matchup_df = df_init
            st.rerun()