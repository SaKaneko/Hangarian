# 256bit ビット列配列マッチング Python ライブラリ設計書

## 1. 目的

2 つの 256bit ビット列配列 `A` と `B` を入力として、各要素間の距離をコストに変換し、割当問題として最適なマッチングを求める Python ライブラリを提供する。

本ライブラリは以下を満たす。

- 256bit ビット列を安全に受け取れる
- 配列サイズが異なる場合にも扱える
- 総コスト最小の 1 対 1 マッチングを返せる
- 将来的に距離関数やソルバを差し替えられる

---

## 2. 想定ユースケース

- SimHash / fingerprint / ハッシュ値同士の対応付け
- 2 群の候補集合から総ハミング距離最小の対応を求める
- 片側の要素数が多い場合でも、未割当要素を明示したい

---

## 3. スコープ

### 3.1 初版で対応する内容

- 256bit ビット列の入力受理
- ハミング距離に基づくコスト計算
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

| 用語 | 意味 |
| --- | --- |
| bit vector | 256bit のビット列 |
| cost | 2 要素間の距離。初版ではハミング距離 |
| match | 1 対 1 で対応付けられた要素対 |
| unmatched | 対応相手を持たない要素 |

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
- XOR と `bit_count()` によるハミング距離計算が簡潔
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

### 6.1 初期実装

コストは 2 要素 `x`, `y` に対して以下とする。

```python
cost(x, y) = (x ^ y).bit_count()
```

結果の範囲は `0..256`。

### 6.2 将来拡張

内部 API は距離関数を差し替え可能にしておく。

```python
CostFunction = Callable[[int, int], int | float]
```

これにより、将来的に重み付き距離やドメイン固有スコアへ拡張できる。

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

### 9.1 メイン関数

```python
def match_bit_vectors(
    left: Sequence[BitVectorInput],
    right: Sequence[BitVectorInput],
    *,
    unmatch_cost: int | float | None = None,
    cost_fn: CostFunction | None = None,
) -> MatchResult:
    ...
```

### 9.2 戻り値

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

### 9.3 API 意図

- インデックスベースで返すことで、元データを失わない
- `pairs` は入力順ではなく、解として得られた対応の集合
- 利用者側で元要素を参照しやすい

### 9.4 使用例

```python
from hangarian import match_bit_vectors

result = match_bit_vectors(
    left=["0f" * 32, "f0" * 32],
    right=["00" * 32, "ff" * 32, "0f" * 32],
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
  normalize.py
  distance.py
  matrix.py
  solver.py
  result.py
  exceptions.py
```

### 10.1 各モジュールの責務

| モジュール | 責務 |
| --- | --- |
| `api.py` | 公開 API の受け口 |
| `normalize.py` | 入力値を 256bit 整数へ正規化 |
| `distance.py` | ハミング距離などのコスト関数 |
| `matrix.py` | コスト行列生成、ダミー追加 |
| `solver.py` | ソルバ抽象と SciPy 実装 |
| `result.py` | `MatchPair`, `MatchResult` 定義 |
| `exceptions.py` | 入力不正やソルバ依存例外 |

---

## 11. 処理フロー

1. `left`, `right` を受け取る
2. 各要素を 256bit 整数へ正規化する
3. `cost_fn` に基づいてコスト行列を構築する
4. `unmatch_cost` の有無に応じて矩形のまま解くか、ダミーで正方化する
5. ソルバを実行する
6. ダミーとの対応を未割当へ振り分ける
7. `MatchResult` を返す

---

## 12. 例外設計

| 例外名 | 用途 |
| --- | --- |
| `InvalidBitVectorError` | 入力の形式や長さが不正 |
| `EmptyInputError` | 両側空配列など、扱い方を明示したい場合 |
| `SolverUnavailableError` | SciPy 未導入などでソルバが使えない |

### 12.1 空配列の扱い

- `left` と `right` が両方空: 空の `MatchResult` を返す
- 片側のみ空:
  - `pairs = []`
  - 非空側の全インデックスを `unmatched_*` に入れる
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
- 異常入力
  - 桁不足 / 桁超過
  - 不正文字
  - 範囲外整数
- `unmatch_cost` 指定時の未割当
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
2. ハミング距離関数実装
3. コスト行列生成
4. ソルバラッパ実装
5. `match_bit_vectors()` 実装
6. 異サイズ・空配列・異常入力を含むテスト追加

---

## 16. 設計上の結論

初版は以下の方針とする。

- 内部表現は Python `int`
- 距離はハミング距離
- サイズ不一致は標準対応
- 未割当許容のため `unmatch_cost` を将来互換を保ったまま API に含める
- ソルバは抽象化し、初版は SciPy バックエンドを採用する

この構成により、まずは小さく安定した実装を作りつつ、後から純粋な Hungarian 実装や追加距離関数へ拡張しやすい。
