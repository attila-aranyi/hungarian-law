/-!
# HuLaw.Basic: core types for Hungarian law as Lean data

Hand-written. Generated modules import only this file.

The law is plain data. Faults are data. Each check is a Boolean function, and each check
module proves, with `decide +kernel`, that the check returns exactly the stated fault list.
Core Lean only: no Mathlib, no `native_decide`, no axioms.

The model follows `lean-dutch-law` (and, before it, `lean-canadian-law` and `lean-us-law`):
each reference carries the claimed position of its target in a balanced binary tree, so the
kernel looks the position up and compares instead of searching. A heap code `c` is read from
its lowest bit upward: `1` is the root, an even bit goes left, an odd bit goes right. Code `0`
(or any code with no node) is `none`, which is how the generator marks a target it could not
find; the check then fails and the reference appears in the proved fault list.

Unlike the Dutch data, Hungarian sources do not tag cross-references in the law text, so the
references are extracted from the text by `tools/` (a parser), and its precision is measured
separately. The kernel proves the fault list for the references extracted, nothing more.
-/

namespace HuLaw

/-- A binary tree; an act's structural elements are stored in document order (in-order). -/
inductive T (α : Type) where
  | leaf : T α
  | node : T α → α → T α → T α

/-- Look up heap code `c` (root = 1; lowest bit first: 0 = left, 1 = right). -/
def T.at {α : Type} : T α → Nat → Option α
  | .leaf, _ => none
  | .node l x r, c =>
    if c == 0 then none
    else if c == 1 then some x
    else if c % 2 == 0 then T.at l (c / 2) else T.at r (c / 2)

/-- One structural element of an act, with its Hungarian name as `kind`:
    `"könyv"`, `"rész"`, `"cím"`, `"fejezet"`, `"alcím"`, `"szakasz"` (§), `"cikk"`
    (Alaptörvény), `"melléklet"`.
    - `nr`: its designation as printed (`"6:8"`, `"12/A"`, `"ELSŐ"`, `"R"`), `""` if none.
    - `parent`: heap code of the enclosing element, `0` = the act itself.
    - `live`: `false` when the element is repealed (`hatályon kívül helyezve`) but kept as a
      placeholder.
    - `subs`: its bekezdések, pontok and alpontok, for example `["1", "2", "2.a", "2.b", "3"]`.
      The text itself is not stored in Lean. -/
structure Node where
  kind : String
  nr : String
  parent : Nat
  live : Bool
  subs : List String

/-- One act (jogszabály) in one consolidated state.
    `id` uses the NJT scheme, for example `"2013-5-00-00"` for the Ptk. -/
structure Act where
  id : String
  kind : String
  title : String
  state : String
  nodes : T Node

/-- Does the ancestor chain starting at heap code `c` contain the containers `w`
    (nearest first) as a subsequence? `fuel` bounds the walk (nesting depth). -/
def within (t : T Node) : Nat → List (String × String) → Nat → Bool
  | _, [], _ => true
  | 0, _ :: _, _ => false
  | fuel + 1, (k, n) :: w, c =>
    match t.at c with
    | none => false
    | some x =>
      if x.kind == k && x.nr == n then within t fuel w x.parent
      else within t fuel ((k, n) :: w) x.parent

/-- Does the node at `pos` in `t` have this kind and number, inside these containers? -/
def hits (t : T Node) (kind nr : String) (w : List (String × String)) (pos : Nat) : Option Node :=
  match t.at pos with
  | none => none
  | some x => if x.kind == kind && x.nr == nr && within t 32 w x.parent then some x else none

/-- A reference from an act to itself. `site` is the citing element (`"6:8"`); the target
    is the node of kind `kind` and number `nr`, inside containers `w`, claimed to be at heap
    code `pos`. `sub` is the bekezdés or pont named in the reference (`"2"`, `"2.a"`), `""` if
    none; it must be among the target's `subs`. -/
structure IRef where
  site : String
  kind : String
  nr : String
  sub : String
  w : List (String × String)
  pos : Nat

/-- Does the node have this bekezdés or pont (`""` = the node itself)? -/
def hasSub (x : Node) (sub : String) : Bool :=
  sub == "" || x.subs.contains sub

/-- Internal references that resolve to no node of the act, or to a node without the named
    bekezdés or pont. Each fault is `(site, kind, nr, sub)`. -/
def intFaults (a : Act) : List IRef → List (String × String × String × String)
  | [] => []
  | q :: qs =>
    match hits a.nodes q.kind q.nr q.w q.pos with
    | some x => if hasSub x q.sub then intFaults a qs else (q.site, q.kind, q.nr, q.sub) :: intFaults a qs
    | none => (q.site, q.kind, q.nr, q.sub) :: intFaults a qs

/-- Internal references that resolve, but to a repealed placeholder. -/
def intRepealed (a : Act) : List IRef → List (String × String × String)
  | [] => []
  | q :: qs =>
    match hits a.nodes q.kind q.nr q.w q.pos with
    | some x => if x.live then intRepealed a qs else (q.site, q.kind, q.nr) :: intRepealed a qs
    | none => intRepealed a qs

/-- A reference to another act. `target` is the cited act's data, `kind = ""` means the
    reference names the whole act. `sub` as in `IRef`. -/
structure ERef where
  site : String
  actId : String
  target : Act
  kind : String
  nr : String
  sub : String
  w : List (String × String)
  pos : Nat

/-- External references that name a node (or a bekezdés or pont of it) the cited act does not
    have, or whose target data is not the act they claim to cite.
    Each fault is `(site, actId, nr, sub)`. -/
def extFaults : List ERef → List (String × String × String × String)
  | [] => []
  | q :: qs =>
    if q.target.id != q.actId then (q.site, q.actId, q.nr, q.sub) :: extFaults qs
    else if q.kind == "" then extFaults qs
    else
      match hits q.target.nodes q.kind q.nr q.w q.pos with
      | some x => if hasSub x q.sub then extFaults qs else (q.site, q.actId, q.nr, q.sub) :: extFaults qs
      | none => (q.site, q.actId, q.nr, q.sub) :: extFaults qs

end HuLaw
