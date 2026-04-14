# LaTeX 수식 참조 테이블

논문에서 자주 등장하는 수식 표기법과 LaTeX 변환 참조.

## 그리스 문자

| 기호 | LaTeX | 이름 |
|------|-------|------|
| α | `\alpha` | 알파 |
| β | `\beta` | 베타 |
| γ | `\gamma` | 감마 |
| δ | `\delta` | 델타 |
| ε | `\epsilon` | 엡실론 |
| θ | `\theta` | 세타 |
| λ | `\lambda` | 람다 |
| μ | `\mu` | 뮤 |
| σ | `\sigma` | 시그마 |
| φ | `\phi` | 피 |
| ω | `\omega` | 오메가 |

## 연산자 및 관계

| 기호 | LaTeX | 설명 |
|------|-------|------|
| ∑ | `\sum_{i=1}^{n}` | 합 |
| ∏ | `\prod_{i=1}^{n}` | 곱 |
| ∫ | `\int_{a}^{b}` | 적분 |
| ∂ | `\partial` | 편미분 |
| ∇ | `\nabla` | 그래디언트 |
| ≈ | `\approx` | 근사 |
| ≠ | `\neq` | 같지 않음 |
| ≤ | `\leq` | 이하 |
| ≥ | `\geq` | 이상 |
| ∈ | `\in` | 원소 |
| ∀ | `\forall` | 모든 |
| ∃ | `\exists` | 존재 |
| → | `\rightarrow` | 화살표 |
| ⇒ | `\Rightarrow` | 이중 화살표 |

## ML/DL 자주 쓰이는 수식 패턴

```latex
% 소프트맥스
\text{softmax}(z_i) = \frac{e^{z_i}}{\sum_{j=1}^{K} e^{z_j}}

% 크로스 엔트로피 손실
\mathcal{L} = -\sum_{i=1}^{N} y_i \log(\hat{y}_i)

% 어텐션
\text{Attention}(Q, K, V) = \text{softmax}\left(\frac{QK^T}{\sqrt{d_k}}\right)V

% L2 정규화
\mathcal{L}_{reg} = \mathcal{L} + \lambda \sum_{i} \|w_i\|_2^2

% 확률 분포
p(x|\theta) = \frac{1}{Z(\theta)} \exp\left(-E(x; \theta)\right)

% 기댓값
\mathbb{E}_{x \sim p(x)}[f(x)] = \int f(x) p(x) dx

% KL 발산
D_{KL}(p \| q) = \sum_{x} p(x) \log \frac{p(x)}{q(x)}

% 행렬 표기
\mathbf{W} \in \mathbb{R}^{d \times d}

% argmin/argmax
\theta^* = \arg\min_{\theta} \mathcal{L}(\theta)
```

## 상/하첨자 및 장식

| 표기 | LaTeX |
|------|-------|
| x² | `x^{2}` |
| xᵢ | `x_{i}` |
| x̂ | `\hat{x}` |
| x̄ | `\bar{x}` |
| x̃ | `\tilde{x}` |
| ẋ | `\dot{x}` |
| x* | `x^{*}` |
| xᵀ | `x^{T}` 또는 `x^\top` |

## 괄호/구분자

| 용도 | LaTeX |
|------|-------|
| 자동 크기 | `\left( ... \right)` |
| 행렬 | `\begin{bmatrix} a & b \\ c & d \end{bmatrix}` |
| 조건부 | `\begin{cases} ... \end{cases}` |
| 노름 | `\| x \|` 또는 `\lVert x \rVert` |
| 내적 | `\langle x, y \rangle` |
