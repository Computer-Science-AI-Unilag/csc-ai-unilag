"""8-puzzle model: immutable row-major tuple; 0 denotes the blank."""
import random
from .search import Search
GOAL=(1,2,3,4,5,6,7,8,0)

def validate(board):
    if not isinstance(board,(list,tuple)) or len(board)!=9 or any(type(v) is not int for v in board) or sorted(board)!=list(range(9)):
        raise ValueError('Board must contain each integer 0 through 8 exactly once.')
    return tuple(board)

def solvable(board):
    a=[n for n in board if n]
    return sum(a[i]>a[j] for i in range(8) for j in range(i+1,8))%2==0

def successors(board):
    blank=board.index(0);row,col=divmod(blank,3)
    for action,dr,dc in [('U',-1,0),('R',0,1),('D',1,0),('L',0,-1)]:
        r,c=row+dr,col+dc
        if 0<=r<3 and 0<=c<3:
            target=3*r+c;b=list(board);b[blank],b[target]=b[target],b[blank]
            yield action,tuple(b),1

def heuristic(board,kind='manhattan'):
    if kind=='zero':return 0
    if kind=='misplaced':return sum(v!=i+1 for i,v in enumerate(board) if v)
    return sum(abs(i//3-(v-1)//3)+abs(i%3-(v-1)%3) for i,v in enumerate(board) if v)

def shuffle(steps=15,seed=42):
    if not 1<=steps<=200:raise ValueError('Shuffle steps must be 1–200.')
    rng=random.Random(seed);board=GOAL;previous=None
    for _ in range(steps):
        choices=[s for a,s,c in successors(board) if s!=previous]
        previous,board=board,rng.choice(choices)
    return board

PRESETS=[('Two moves',(1,2,3,4,0,6,7,5,8)),('Short scramble',shuffle(8,7)),
         ('Medium scramble',shuffle(16,42)),('Long scramble',shuffle(30,9)),
         ('31-move challenge',(8,6,7,2,5,4,3,0,1))]

class Model:
    def __init__(self,preset=0):
        self.initial=PRESETS[preset][1];self.board=self.initial;self.moves=0;self.search=None;self.execution=0
        self.message='Click a tile beside the blank, or use arrow keys to move the blank.'

    def command(self,route,data):
        if route=='reset':
            self.board=self.initial;self.moves=0;self.search=None;self.execution=0;self.message='Board reset.'
        elif route=='configure':
            if 'board' in data:board=validate(data['board'])
            elif 'shuffle' in data:board=shuffle(int(data['shuffle']),int(data.get('seed',42)))
            else:
                idx=int(data.get('preset',0))
                if not 0<=idx<len(PRESETS):raise ValueError('Invalid preset')
                board=PRESETS[idx][1]
            self.initial=self.board=board;self.moves=0;self.search=None;self.execution=0
            self.message='Board loaded.' if solvable(board) else 'Unsolvable board: odd inversion parity. You may inspect or play it; search is blocked.'
        elif route=='move':
            if self.search and self.search.status=='searching':raise ValueError('Stop the search before human play.')
            if 'tile' in data:
                tile=int(data['tile'])
                choices=[(a,b) for a,b,c in successors(self.board) if b[self.board.index(0)]==tile]
            else:choices=[(a,b) for a,b,c in successors(self.board) if a==str(data.get('action','')).upper()]
            if choices:
                self.board=choices[0][1];self.moves+=1;self.search=None;self.execution=0
                self.message='Solved!' if self.board==GOAL else 'Human move.'
            else:self.message='That tile cannot slide into the blank.'
        elif route=='search':
            if not solvable(self.board):raise ValueError('This board cannot reach the standard goal: its inversion count is odd.')
            kind=data.get('heuristic','manhattan')
            if kind not in ('zero','misplaced','manhattan'):raise ValueError('Unknown heuristic')
            self.search=Search(self.board,lambda s:s==GOAL,successors,lambda s:heuristic(s,kind),data.get('method','astar'),data.get('max_expanded',100000),data.get('max_seconds',15))
            self.execution=0;self.message='Planning from the current board. Preview boards are imagined states; the game board does not move yet.'
        elif route=='advance':
            if self.search:
                result=self.search.advance(data.get('batch',1));self.message=f"Search: {result['status'].replace('_',' ')}."
        elif route=='execute':
            if not self.search or self.search.status!='found':raise ValueError('Find a plan before animating it.')
            if self.execution<len(self.search.solution):
                self.board=self.search.states[self.execution+1];self.execution+=1;self.moves+=1
            self.message='Solved!' if self.board==GOAL else f'Executing move {self.execution} of {len(self.search.solution)}.'
        elif route=='stop':
            if self.search:self.search.status='stopped'
            self.message='Stopped. Board preserved.'
        else:raise ValueError('Unknown operation')
        return self.snapshot()

    def snapshot(self):
        return dict(board=self.board,initial=self.initial,goal=GOAL,moves=self.moves,solvable=solvable(self.board),
                    won=self.board==GOAL,message=self.message,execution=self.execution,
                    search=self.search.snapshot() if self.search else None,
                    presets=[n for n,b in PRESETS],preset=next((i for i,(n,b) in enumerate(PRESETS) if b==self.initial),-1))
