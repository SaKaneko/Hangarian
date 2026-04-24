# 256bit ビット列配列マッチング Python ライブラリ設計書

## 1. 目的

システムにインストール済みの SimHash256 ライブラリで生成した 256bit ハッシュ値配列 `A` と `B` を入力として、各要素間の距離をコストに変換し、割当問題として最適なマッチングを求める Python ライブラリを提供する。

本ライブラリは以下を満たす。

- 256bit ビット列を安全に受け取れる
- ハッシュ値の生成処理を SimHash256 ライブラリに委譲できる
- 配列サイズが異なる場合にも扱える
- 総コスト最小の 1 対 1 マッチングを返せる
- 将来的に距離関数やソルバを差し替えられる

---

## 2. 想定ユースケース

- SimHash256 で生成した fingerprint / ハッシュ値同士の対応付け
- 2 群の候補集合から SimHash256 の距離に基づく総コスト最小の対応を求める
- 片側の要素数が多い場合でも、未割当要素を明示したい

---

## 3. スコープ

### 3.1 初版で対応する内容

- SimHash256 による 256bit ハッシュ値生成
- 256bit ビット列の入力受理
- SimHash256 の距離計算に基づくコスト計算
- 類似度閾値によるマッチ結果の後段フィルタ
- 割当問題ソルバによる最適マッチング
- 配列サイズ不一致時の未割当要素の返却
- Python ライブラリとしての API 提供

### 3.2 初版では対応しない内容

- GPU 最適化
- 256bit 以外の任意ビット長一般化
- 近似解法
- ストリーミング入力

---

## 4. 用語

| 用語       | 意味                                                     |
| ---------- | -------------------------------------------------------- |
| bit vector | 256bit のビット列                                        |
| cost       | 2 要素間の距離。初版では SimHash256 ライブラリが返す距離 |
| match      | 1 対 1 で対応付けられた要素対                            |
| unmatched  | 対応相手を持たない要素                                   |

---

## 5. 入力仕様

### 5.1 公開入力型

初版では各要素として以下を受け付ける。

- `int` : `0 <= x < 2**256`
- `bytes` : 長さ 32
- `str` : 長さ 256 の `'0'` / `'1'` 文字列
- `str` : `0x` プレフィックス付きまたはなしの 64 桁 16 進文字列

配列全体は `Sequence[...]` を受け付ける。

### 5.2 内部正規化

全入力は内部で Python の `int` に正規化する。

理由:

- 256bit を過不足なく保持できる
- SimHash256 の入出力と相互変換しやすい
- `bytes` / 2 進文字列 / 16 進文字列からの変換が容易

### 5.3 バリデーション

以下は例外とする。

- 要素型が未対応
- 256bit に収まらない整数
- 長さ不正の `bytes`
- 文字種または桁数が不正な文字列

例外クラスは `InvalidBitVectorError` を用いる。

---

## 6. コスト関数

### 6.0 外部依存

ハッシュ値の生成と要素間距離の計算には、システムにインストール済みの SimHash256 ライブラリを使用する。

- ハッシュ生成: 入力データから 256bit ハッシュ値を得る処理は SimHash256 に委譲する
- 距離計算: 2 つのハッシュ値の距離は SimHash256 の提供 API を通して取得する
- 類似度計算: 最終マッチ候補の妥当性判定は SimHash256 の `similarity()` を通して取得する

本ライブラリは、SimHash256 が返した 256bit ハッシュ値と距離を Hungarian ベースの割当に接続する責務を持つ。

### 6.1 初期実装

コストは 2 要素 `x`, `y` に対して SimHash256 ライブラリが返す距離とする。

```python
cost(x, y) = simhash256_distance(x, y)
```

結果の範囲は `0..256`。

### 6.2 将来拡張

内部 API は距離関数を差し替え可能にしておく。

```python
CostFunction = Callable[[int, int], int | float]
```

デフォルト実装は SimHash256 を呼び出すラッパにし、これにより将来的に重み付き距離やドメイン固有スコアへ拡張できる。

---

## 7. 配列サイズ不一致時の扱い

本件の重要要件として、`len(A) != len(B)` を標準対応とする。

### 7.1 デフォルト動作

デフォルトでは「小さい側の全要素を、大きい側の一部へ最適割当」する。

- `len(A) < len(B)` の場合:
  - `A` の全要素は必ずどれか 1 つの `B` に割り当てられる
  - 余った `B` は `unmatched_right` に入る
- `len(A) > len(B)` の場合:
  - `B` の全要素は必ずどれか 1 つの `A` に割り当てられる
  - 余った `A` は `unmatched_left` に入る

### 7.2 任意の未割当許容

将来を見据えて `unmatch_cost` をオプションに入れる。

- `unmatch_cost is None`:
  - 通常の矩形割当
- `unmatch_cost is not None`:
  - ダミー行 / 列を追加して正方化
  - 実要素をダミーへ割り当てた場合、その要素は未割当として扱う

この設計により、サイズ差の吸収だけでなく「コストが高すぎる相手とは無理に組ませない」動作に拡張できる。

### 7.3 類似度閾値による後段フィルタ

`similarity_threshold` を任意オプションとして受け付ける。

- `similarity_threshold is None`:
  - ソルバが返したマッチ結果をそのまま採用する
- `similarity_threshold is not None`:
  - 最終的に得られた各 `pair` に対して SimHash256 の `similarity()` を呼ぶ
  - `similarity(left_i, right_j) <= similarity_threshold` の組は不採用とする
  - 不採用になった `left_i`, `right_j` はそれぞれ `unmatched_left`, `unmatched_right` に移す

この閾値判定はコスト行列の生成時ではなく、Hungarian による最適割当の後に適用する。

---

## 8. アルゴリズム方針

### 8.1 ソルバ抽象

公開 API はソルバ実装に依存しないようにする。

```python
class AssignmentSolver(Protocol):
    def solve(self, cost_matrix: Sequence[Sequence[float]]) -> tuple[list[int], list[int]]:
        ...
```

### 8.2 初版ソルバ

初版は `scipy.optimize.linear_sum_assignment` を使う方針とする。

理由:

- 矩形コスト行列を直接扱える
- 実装の安定性が高い
- ライブラリ初版で独自実装よりも品質を担保しやすい

ただし、外部仕様は「最適割当を返すライブラリ」とし、内部はソルバ抽象により後から pure Python の Hungarian 実装へ置換可能にする。

### 8.3 計算量

- コスト行列構築: `O(n * m)`
- 割当計算: 一般に `O(k^3)` 相当（`k = max(n, m)`）

大規模入力では、ボトルネックはソルバよりもコスト行列構築とメモリ使用量になる可能性が高い。

---

## 9. 公開 API 設計

### 9.1 ハッシュ生成補助関数

マッチング前処理として、SimHash256 を用いたハッシュ生成ラッパを提供する。

```python
def generate_simhash256(value: str | bytes) -> int:
    ...
```

この関数は、システム導入済みの SimHash256 ライブラリを呼び出し、戻り値を本ライブラリ内部表現である `int` に正規化して返す。

### 9.2 メイン関数

```python
def match_bit_vectors(
    left: Sequence[BitVectorInput],
    right: Sequence[BitVectorInput],
    *,
    unmatch_cost: int | float | None = None,
    similarity_threshold: float | None = None,
    cost_fn: CostFunction | None = None,
) -> MatchResult:
    ...
```

### 9.3 戻り値

```python
@dataclass(frozen=True)
class MatchPair:
    left_index: int
    right_index: int
    cost: int | float


@dataclass(frozen=True)
class MatchResult:
    pairs: list[MatchPair]
    unmatched_left: list[int]
    unmatched_right: list[int]
    total_cost: int | float
```

### 9.4 API 意図

- インデックスベースで返すことで、元データを失わない
- ハッシュ生成とマッチングを分離し、既存のハッシュ値入力にも対応しやすくする
- 類似度閾値は最終マッチ結果の採否判定にだけ使い、割当最適化のコストとは分離する
- `pairs` は入力順ではなく、解として得られた対応の集合
- 利用者側で元要素を参照しやすい

### 9.5 使用例

```python
from hangarian import generate_simhash256, match_bit_vectors

result = match_bit_vectors(
    left=[generate_simhash256("left-1"), generate_simhash256("left-2")],
    right=[
        generate_simhash256("right-1"),
        generate_simhash256("right-2"),
        generate_simhash256("right-3"),
    ],
    similarity_threshold=0.8,
)

print(result.pairs)
print(result.unmatched_left)
print(result.unmatched_right)
print(result.total_cost)
```

---

## 10. 内部モジュール構成

```text
src/hangarian/
  __init__.py
  api.py
  hash.py
  normalize.py
  distance.py
  matrix.py
  solver.py
  result.py
  exceptions.py
```

### 10.1 各モジュールの責務

| モジュール      | 責務                                                                |
| --------------- | ------------------------------------------------------------------- |
| `api.py`        | 公開 API の受け口                                                   |
| `hash.py`       | SimHash256 を使ったハッシュ生成ラッパ                               |
| `normalize.py`  | 入力値を 256bit 整数へ正規化し、SimHash256 と接続しやすい形へ整える |
| `distance.py`   | SimHash256 を利用した距離計算・類似度計算ラッパ、および追加コスト関数 |
| `matrix.py`     | コスト行列生成、ダミー追加                                          |
| `solver.py`     | ソルバ抽象と SciPy 実装                                             |
| `result.py`     | `MatchPair`, `MatchResult` 定義                                     |
| `exceptions.py` | 入力不正やソルバ依存例外                                            |

---

## 11. 処理フロー

1. 必要に応じて `generate_simhash256()` で入力データから 256bit ハッシュ値を生成する
2. `left`, `right` を受け取る
3. 各要素を 256bit 整数へ正規化する
4. `cost_fn` に基づいて SimHash256 の距離を使ったコスト行列を構築する
5. `unmatch_cost` の有無に応じて矩形のまま解くか、ダミーで正方化する
6. ソルバを実行する
7. ダミーとの対応を未割当へ振り分ける
8. `similarity_threshold` が指定されていれば、残った各ペアに SimHash256 の `similarity()` を適用して閾値以下のペアを未割当に振り分ける
9. 閾値適用後の `pairs` から `total_cost` を再集計する
10. `MatchResult` を返す

---

## 12. 例外設計

| 例外名                   | 用途                                   |
| ------------------------ | -------------------------------------- |
| `InvalidBitVectorError`  | 入力の形式や長さが不正                 |
| `EmptyInputError`        | 両側空配列など、扱い方を明示したい場合 |
| `SolverUnavailableError` | SciPy 未導入などでソルバが使えない     |

### 12.1 空配列の扱い

- `left` と `right` が両方空: 空の `MatchResult` を返す
- 片側のみ空:
  - `pairs = []`
  - 非空側の全インデックスを `unmatched_*` に入れる
  - `total_cost = 0`
- 閾値適用で全ペアが不採用になった場合:
  - `pairs = []`
  - すべての採用候補インデックスを `unmatched_*` に入れる
  - `total_cost = 0`

この挙動は例外より結果返却のほうが利用しやすいため、正常系として扱う。

---

## 13. 品質観点

### 13.1 テスト観点

- 正常入力
  - 同サイズ
  - 異サイズ
  - 完全一致
  - 全ビット反転
  - SimHash256 ラッパ経由で生成したハッシュ値
  - `similarity_threshold` 未指定時は通常の割当結果になる
- 異常入力
  - 桁不足 / 桁超過
  - 不正文字
  - 範囲外整数
- `unmatch_cost` 指定時の未割当
- `similarity_threshold` 指定時に閾値以下のペアが未割当へ移ること
- `similarity(left_i, right_j) == similarity_threshold` の境界条件
- 空配列
- 戻り値の `total_cost` 整合性

### 13.2 再現性

同一コストの複数解がある場合、ソルバ依存で組合せが複数ありうる。  
そのためテストでは「総コスト」と「有効な 1 対 1 制約」を主に検証し、完全なペア順序固定には依存しない。

---

## 14. 実装上の注意

- コスト行列は `n * m` 要素を持つため、大きな入力ではメモリ使用量に注意する
- 初版では分かりやすさを優先し、最適化は後続対応とする
- パッケージ名はリポジトリ名との整合上 `hangarian` を候補とするが、公開時には `hungarian` との命名整合を再確認する

---

## 15. 初版実装ステップ

1. 入力正規化と例外定義
2. SimHash256 を使ったハッシュ生成ラッパ実装
3. SimHash256 を使った距離関数・類似度関数実装
4. コスト行列生成
5. ソルバラッパ実装
6. `match_bit_vectors()` へ `similarity_threshold` 後段フィルタを実装
7. 異サイズ・空配列・閾値境界・異常入力を含むテスト追加

---

## 16. 設計上の結論

初版は以下の方針とする。

- 内部表現は Python `int`
- ハッシュ値の生成と距離計算はシステム導入済みの SimHash256 を利用する
- サイズ不一致は標準対応
- 未割当許容のため `unmatch_cost` を将来互換を保ったまま API に含める
- `similarity_threshold` は最終マッチ結果に対する後段フィルタとして扱う
- ソルバは抽象化し、初版は SciPy バックエンドを採用する

この構成により、ハッシュ生成と類似度距離の責務を SimHash256 に集約しつつ、割当最適化と最終採否判定を分離したまま、後から純粋な Hungarian 実装や追加距離関数へ拡張しやすい。
