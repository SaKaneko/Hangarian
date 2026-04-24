# Hangarian

256bit SimHash の配列同士を、Hungarian assignment で最小コスト対応付けする Python ライブラリです。

## 特徴

- SimHash256 で生成した 256bit ハッシュ値をそのまま扱える
- 配列長が異なる入力でも 1 対 1 の最適対応を計算できる
- `unmatch_cost` により「あえて未対応にする」挙動を選べる
- `similarity_threshold` により低類似度のペアを後段で除外できる

## 動作環境

- Python 3.9 以上
- 依存パッケージ
  - `scipy`
  - `simhash256`

## インストール

リポジトリルートで実行してください。

```bash
pip install -e .
```

## 公開 API

```python
from hangarian import (
    EmptyInputError,
    InvalidBitVectorError,
    MatchPair,
    MatchResult,
    SolverUnavailableError,
    generate_simhash256,
    match_bit_vectors,
)
```

### `generate_simhash256(value)`

文字列または UTF-8 バイト列から SimHash256 を生成し、内部表現である `int` を返します。

```python
from hangarian import generate_simhash256

hash_value = generate_simhash256("example text")
```

### `match_bit_vectors(left, right, *, unmatch_cost=None, similarity_threshold=None, cost_fn=None)`

2 つのビット列配列を受け取り、最小コストの対応付け結果を `MatchResult` で返します。

#### 入力として受け付ける型

各要素には次の形式を使えます。

- `int` (`0 <= x < 2**256`)
- `bytes` (32 バイト)
- 256 桁の 2 進文字列
- 64 桁の 16 進文字列（`0x` プレフィックス付き/なし）

#### 戻り値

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

## 使い方

### 基本例

```python
from hangarian import generate_simhash256, match_bit_vectors

left = [
    generate_simhash256("left-1"),
    generate_simhash256("left-2"),
]
right = [
    generate_simhash256("right-1"),
    generate_simhash256("right-2"),
    generate_simhash256("right-3"),
]

result = match_bit_vectors(left, right)

print(result.pairs)
print(result.unmatched_left)
print(result.unmatched_right)
print(result.total_cost)
```

### 未対応を許容する例

`unmatch_cost` を指定すると、高コストな組み合わせを無理に採用せず未対応にできます。

```python
from hangarian import match_bit_vectors

result = match_bit_vectors(
    left=[0, (1 << 256) - 1],
    right=[0, 0],
    unmatch_cost=10,
)
```

### 類似度しきい値を使う例

Hungarian による割当後、類似度がしきい値以下のペアを除外します。

```python
from hangarian import match_bit_vectors

result = match_bit_vectors(
    left=[0],
    right=[(1 << 256) - 1],
    similarity_threshold=0.5,
)
```

## 例外

- `InvalidBitVectorError`: 入力形式や桁数が不正
- `SolverUnavailableError`: `scipy` が利用できない
- `EmptyInputError`: 現状の公開 API では予約済みの例外

`left` と `right` が両方空でも例外は送出せず、空の `MatchResult` を返します。

## 開発用コマンド

```bash
make build
make test
```

## 補足

- 本リポジトリ名およびパッケージ名は `hangarian` です
- 詳細な設計方針は `doc/design.md` を参照してください
