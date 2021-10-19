import cv2 as cv
import numpy as np
import math



class Point:
    def __init__(self, x, y):
        self.x = x
        self.y = y


class Size:
    def __init__(self, w, h):
        self.w = w
        self.h = h


class ColorRange:
    def __init__(self, l, u):
        self.lower = np.array(l)
        self.upper = np.array(u)


class Platform:
	WIDTH = 31

	def __init__(self, lth, lvl, lcn, main=False):
		self.length   = lth
		self.level    = lvl
		self.location = Point(lcn[0], lcn[1]) 
		self.main     = main    # True means this platform contains exit door


class Direction:
    L = False
    R = True


class VDirection:
    U = False
    D = True


class State:
    STAND = 0
    JUMP  = 1
    DEAD  = 2
    FLY   = 3


class Obj:
    def __init__(self, p, s, c):
        self.position = Point(     p[0], p[1])
        self.size     = Size(      s[0], s[1]) 
        self.clr_rng  = ColorRange(c[0], c[1])

    def get_platform(self, mp):
        # tuple of Platform, Point -> Platform, int
        # Return the platform under object with distance from edge
        #   if no platform underneath return None
        def find_platform(pms, p):
            if pms == ():
                return None, 0
            else:
                pm = pms[0]
                if pm.location.x <= p.x <= (pm.location.x + pm.length):
                    if 1 < abs(p.y - pm.location.y) < 40:
                        return pm, (self.position.x - pm.location.x)

                return find_platform(pms[1:], p)
        
        return find_platform(mp, self.position)



class Entity(Obj):
    def __init__(self, d, st, sp, p, sz, cr):
        super().__init__(p, sz, cr)
        self.direction = d
        self.state     = st
        self.speed     = sp

    def update_status(self, img, gs):
        raise NotImplementedError(" This method is not implemented ")


class Samurai(Entity):
    SPEED = 30
    SIZE  = (100, 100)
    CR    = ((75 , 130, 170),
             (120, 200, 255))

    def __init__(self):
        super().__init__(Direction.L, State.STAND, self.SPEED, 
                         (453, 354), self.SIZE, self.CR)

                
    def update_status(self, img, gs):
        # None -> Point
        # Find sword in image
        def find_sword():
            sc = (178, 187, 190)
            bsx = self.position.x - 40
            bsy = self.position.y - 40

            im = img[bsy:bsy+80, bsx:bsx+80].copy()
            res = np.where((im == sc).all(axis=2))
            
            if len(res[0]) == 0:
                return None
            else:
                return Point(bsx + res[1][0], 
                             bsy + res[0][0])


        swordp = find_sword()

        if swordp is None:
            self.direction = None
        elif swordp.x < self.position.x:
            self.direction = Direction.R
        elif swordp.x > self.position.x:
            self.direction = Direction.L
        else:
            self.direction = None

        pltfrm, dst = self.get_platform(gs.map)

        if pltfrm is None:
            self.state = State.JUMP
        else:
            self.state = State.STAND



class Enemy(Entity):
    def __init__(self, d, st, sp, p, sz, cr):
        super().__init__(d, st, sp, p, sz, cr)

    def update_status(self, _, gs):
        old_enms = gs.old_enms[0]
        if old_enms is None: return
        # tuple of Enemy, Point, None|tuple(int, Point) -> Point, None
        # Return the closest Point(Enemy) from tuple of Enemy(s)
        #   relative to given Point, None if no Point is close
        #   acc is used as an accumulator for comparison
        def closest(tops, p, acc=None):
            if tops == ():
                return acc if acc is None else acc[1] 
            else:
                st = tops[0]
                dst = math.dist((st.position.x, st.position.y), 
                                (self.position.x, self.position.y))
                if (type(st) == type(self)) and (dst <= 100):
                    if (acc is None) or dst < acc[0]:
                        return closest(tops[1:], p, (dst, st.position)) 
                else:
                    return closest(tops[1:], p, acc)
        
        old_pos = closest(old_enms, self.position)

        if old_pos is None: 
            return
        if old_pos.x > self.position.x:
            self.direction = Direction.L
        elif old_pos.x == self.position.x:
            self.direction = None
        else:
            self.direction = Direction.R

        self.speed = abs(old_pos.x - self.position.x)

        return old_pos


class Bird(Enemy):
    CR = ((80 , 115, 140),
          (255, 120, 255))
    SIZE = (80, 80)

    def __init__(self, *args):
        super().__init__(*args, sz=self.SIZE, cr=self.CR)
        self.state = State.FLY
 

class Burger(Enemy):
    CR = ((15, 120, 164),
          (20, 140, 240))
    SIZE = (80, 70)

    def __init__(self, *args):
        super().__init__(*args, sz=self.SIZE, cr=self.CR)
        self.state = State.STAND 

    def update_status(self, imgs, gs):
        old_pos = super().update_status(imgs, gs)

        if old_pos is None: return

        pltfrm, dst = self.get_platform(gs.map)

        if pltfrm is None:
            if (old_pos.y < self.position.y and
                    self.speed < 15):
                self.state = State.DEAD
            else:
                self.state = State.JUMP 
        else:
            self.state = State.STAND



class GoldBag(Obj):
    CR = ((20 , 125, 255),
          (128, 218, 255))
    SIZE = (50, 40)

    def __init__(self):
        super().__init__((0, 0), self.SIZE, self.CR)
        self.count    = 15

		

class GameState:
    def __init__(self, lvl):
        self.running  = True
        self.samurai  = Samurai()
        self.lifes    = 9
        self.enemies  = () 
        self.old_enms = (None,) * 8
        self.gb       = GoldBag()
        self.map      = lvl 



class Action:
    def __init__(self, drc):
        self.direction = drc

class Move(Action):
    def __init__(self, drc, goal):
        super().__init__(drc)
        self.goal = goal 

class Attack(Action):
    def __init__(self, drc, dwn=False):
        super().__init__(drc)
        self.down_attk = dwn

class Jump(Move):
    def __init__(self, drc, goal, vdrc):
        super().__init__(drc, goal)
        self.vert_direction = vdrc


# CONSTANTS
GC_SP   = 470, 170
WIDTH   = 965
HEIGHT  = 600
MAP_1   = (Platform(606, 1, (178, 398), main=True), 
		   Platform(117, 0, (0  , 533)),
		   Platform(84 , 2, (0  , 266)), Platform(142, 2, (411, 266)),
		   Platform(175, 3, (178, 133)), Platform(175, 3, (611, 133)),
		   Platform(84 , 2, (879, 266)), Platform(118, 0, (845, 533))) 

# ---------------------------------------------------------------------------------------
# DATA DEFINITIONS:
#
# Point is Point(int[0, WIDTH], int[0, HEIGHT])
# Interp. Represents a position/pixel on the game image/map/screen
#           int -> x coordinate
#           int -> y coordinate
#
PNT1 = Point(0, 0)                      # TOP-LEFT    Corner
PNT2 = Point(WIDTH // 2, HEIGHT // 2)   # MIDDLE
PNT2 = Point(WIDTH, HEIGHT)             # BOTTOM-LEFT Corner
#
# def fn_for_pt(pt : Point):
#   ...(pt.x, pt.y)
#
# Template rules used:
# - Atomic Non-Distinct : int
# - Atomic Non-Distinct : int
#
# Size is Size(int[1, 70], int[1, 70])
# Interp. Represent size of object/entity
#           int -> Width
#           int -> Height
#
S1 = Size(1, 1)     # Smallest possible size
S2 = Size(50, 50)   # Usual size
S3 = Size(70, 70)   # Largest possible size
#
# def fn_for_sz(s : Size):
#   ...(s.w, s.h)
#
# Template ruels used:
# - Atomic Non-Distinct : int
# - Atomic Non-Distinct : int
#
#
# INVARIANTS:
# - Each Platform leads to lower and upper level platforms only.
# - Only one Platform can be the main per game map.
#
# Platform is Platform(int, int, tuple(int, int)) 
# Interp. represent in game platforms player can walk/jump on
#			int 			-> Length of the platform
#			int 			-> Level of the platform from the ground 
#								with 0 being the lowest
#			tuple(int, int) -> Position of the top-left corner
#								of the platform
#			boolean			-> Whether the specified platform is the main platform
#								which means it contains level door in the middle
#
P1 = Platform(100, 2, (50, 100))
#
# def fn_for_plfrm(p : Platform):
# 	 ...(p.length,								# int 
# 		 p.level,								# int 
# 	 	 fn_for_pt(p.location),         		# Point 
# 		 p.main)								# boolean	
#
# Template rules used:
# - compound: 4 fields
# - Atomic Non-Distinct : int
# - Atomic Non-Distinct : int
# - Reference : Point
# - Atomic Non-Distinct : boolean
#
#
# Direction is one of:
# - Direction.L -> False
# - Direction.R -> True
# Interp. Represent horizontal direction 
#           L -> Left  direction
#           R -> Right direction
#
# <Examples are redundant in enumeration>
#
# def fnc_for_dr(dr : Direction):
# 	 if dr == Direction.L:
# 	 	 ...
# 	 elif dr == Direction.R:
# 	 	 ...
#
# Template rules used:
# - One of: 2 cases
# - Atomic distinct : False
# - Atomic distinct : True
#
#
# VDirection is one of:
# - Direction.U -> False
# - Direction.D -> True
# Interp. Represent vertical direction
#           U -> Up   direction
#           D -> Down direction
#
# <Exapmles are redundant in enumeration>
#
#
# State is one of:
# - State.STAND -> 0
# - State.JUMP  -> 1
# - State.DEAD  -> 2
# Interp. Represents the state of an entity
#           STAND -> Entity is standing
#           JUMP  -> Entity is in mid jump
#           DEAD  -> Entity is dead
# 
# <Examples are redundant in enumeration>
#
# def fnc_for_st(st : State):
# 	 if st == State.STAND:
# 	 	 ...
# 	 elif st == State.JUMP:
# 		 ...
# 	 elif st == State.DEAD:
#		 ...
#
# Template rules used:
# - One of: 3 cases
# - Atomic distinct : 0
# - Atomic distinct : 1
# - Atomic distinct : 2
#
#
# Obj is Obj(Point, Size, ColorRange)
# Interp. Represents a any game object moving or non-moving
#           Point      -> is object's position in game map
#           Size       -> is object's size
#           ColorRange -> is object's color 
#
OBJ1 = Obj((120, 40), (50, 50), ((0  , 0  , 0  ),
                                 (255, 255, 255)))
OBJ2 = Obj((70 , 20), (25, 35), ((120, 120, 120),
                                 (140, 130, 205)))
#
#
#
# Entity is Entity(Direction, State, int, tuple(int, int), tuple(int, int),
#                  tuple(tuple(int, int, int), tuple(int, int, int)))
# Interp. Represents a moving game object/entity
#           Direction  -> What direction is the entity facing
#           State      -> Current state of the entity
#           int        -> Entity movement speed
#           tuple      -> Position of the entity in game map
#           tuple      -> Size of the entity
#           tuple      -> Color of the entity in game
#           
#
E1 = Entity(Direction.L, State.STAND, 10, (50 ,  50), (30, 50), ((130, 70 , 10),
                                                                 (200, 120, 20))) 
E2 = Entity(Direction.R, State.JUMP,  19, (207, 403), (45, 60), ((30 , 40,  7),
                                                                 (100, 60, 13))) 
#
# 
#
# INVARIANT:
# A) There is only one samurai per game
# B) Samurai has 9 lifes per full run
#
# Samurai is Samurai() which is each of:
# - Entity
# - State
# Interp. Is the main playable character in the game
#           Entity -> represents the samurai as a game entity
#           State  -> current state of the samurai in game
#
#
#
# Enemy is Enemy(<Same as Entity>) (Inherits Entity)
# Interp. Represents an enemy in the game
#
E1 = Enemy((40 ,  20), Direction.L, 10, (40, 40), (70, 50), ((200, 200, 200),
                                                             (255, 255, 255)))
E2 = Enemy((300, 130), Direction.R, 15, (50, 45), (40, 40), ((40, 40, 40),
                                                             (75, 75, 75)))
#
#
#
# GameState is GameState(Level) and each of:
# - samurai
# - lives
# - tuple(enemies)
# - gb
# Interp. Represent the current game state where:
#           samurai -> is current game Samurai
#           lives   -> lives left in current game
#           enemies -> tuple of visible enemies
#           gb      -> is current game GoldBag
#
GS1 = GameState(MAP_1)
#
# def fn_for_gs(gs : GameState):
#     ...(fn_for_sm(gs.samurai),
#         gs.lives,
#         fn_for_loenm(gs.enemies),
#         fn_for_gb(gs.gb),
#         fn_for_lopltfrm(gs.level))
#
# Template rules used:
# - compound : 5 fields
# - Reference : Samurai
# - Atomic Non-Distinct : int
# - Tuple of : Reference : Enemy
# - Reference : GoldBag
# - Tuple of : Reference : Platform
#
#
#
# Generative Recursion Template:
#
# def gen_rec(x):
#   if isTrivial(x):
#       return trivialAnswer(x)
#   else:
#       return gen_rec(next_problem(x))
#
# Backtracking Search Template:
#
# def fn_for_x(x):
#   return fn_for_lox(x.children)
#
# def fn_for_lox(lox):
#   if empty(lox):
#       return False
#   elif isAnswer(lox[0]):
#       return return lox[0] 
#   else:
#       ans = fn_for_x(lox[0])
#       if ans is False:
#           return fn_for_lox(lox[1:])
#       else:
#           return ans
#
#
#
# Action is Action(Direction)
# Interp. Represents a Samurai action in game
#           Direction -> Is horizontal direction(left|right) of the action
#
A1 = Action(Direction.L)
A2 = Action(Direction.R)
# 
#
# Move is Move(Direction, int) (Inherits Action)
# Interp. Represents horizontal movement of the Samurai
#           Direction -> <Same as Action>
#           int       -> Is number of pixels to travel in the
#                        specified direction
#
M1 = Move(Direction.L, 15) # Move to the left  15 pixels
M2 = Move(Direction.R, 70) # Move to the right 70 pixels
#
#
# Attack is Attack(Direction, bool) or
#           Attack(Direction) Default bool is False - (Inherits Action)
# Interp. Represents attack by Samurai at specific direction
#           Direction -> <Same as Action>
#           bool      -> Is whether the attack is downwards or not
#
ATT1 = Attack(Direction.L       ) # Attack at the left     direction
ATT2 = Attack(Direction.R,  True) # Attack at the downward direction
#
#
# Jump is Jump(Direction, int, VDirection) (Inherits Move)
# Interp. Represent jump by Samurai at specific 2d direction
#           Direction  -> Horizontal vector
#           int        -> <Same as Move>
#           VDirection -> Vertical vector
#
J1 = Jump(Direction.L, 30, VDirection.U) # Jump Left-Up    30 pixels
J2 = Jump(Direction.R, 20, VDirection.D) # Jump Right-Down 20 pixels
#
#
# Path is tuple of Point
# Interp. Represents multiple points that lie on platforms
#           that lead to an objective at the end
#
PTH1 = (Point(50, 50), Point(100, 70), Point(300, 100))
#
#
# ---------------------------------------------------------------------------------------
# FUNCTIONS DEFINITIONS:
#
# -- WORLD DESIGN --
#
# Main Loop
#
# <Tested Implicitly>
#
def main():
    paused = False
    f_gen  = frame_gen("demo.avi")
    frm    = next(f_gen)
    gs     = GameState(MAP_1)
    while not (frm is None):
        if not paused:
            # Collect current(fresh) game data
            gs   = detect(frm, gs)
            # Based on GameState setup a set of optimal interventions 
            acns = intervene(gs)
            # Draw both collected data and interventions on game img
            draw(frm, gs, acns) 
            # Get a new frame
            frm = next(f_gen)

        key = cv.waitKey(10)
        # Exit  if 'q' key is pressed,
        # Pause if 'p' key is pressed
        if key == ord('q'):
            break 
        elif key == ord('p'):
            paused = not paused
    
# GameState -> tuple of Action
# Setup a set of optimal actions to follow in order
#   to survive and reach game's objectives
#
# <Use 'python tests.py actions' to test this function>
#
def intervene(gs):
    # Point, Point, Direction -> bool
    # Return whether direction from pa to pb
    #   is the same as drc
    def drc_align(pa, pb, drc):
        return drc == (Direction.L if
                       pa.x > pb.x else
                       Direction.R)

    #  int -> tuple of Platform
    # Return Platforms which has
    #   the same level as lvl
    def get_pms_bylvl(lvl):
        pms = ()
        for pm in gs.map:
            if pm.level == lvl:
                pms = pms + (pm,)
        return pms

    # tuple of Platform -> tuple of Pair of Point 
    # Return ends of each platform in pms
    def pms_to_pnts(pms, acc=()):
        if pms == ():
            return acc
        else:
            fst = pms[0]
            edga = (None if fst.location.x == 0 else
                    Point(fst.location.x + (gs.samurai.size.w // 2),
                          fst.location.y - (gs.samurai.size.h // 2)))
            edgb = (None if fst.location.x > 800 else
                    Point(fst.location.x + fst.length - (gs.samurai.size.w // 2),
                          fst.location.y - (gs.samurai.size.h // 2)))
            return pms_to_pnts(pms[1:], acc + ((edga, edgb),))

    # None -> tuple of Path 
    # Produce a tuple of Path containing 
    #   key locations to follow
    #   to reach either GoldBag or exit,
    #   represents the shortest path to
    #   objective, returns 1 or more paths
    def shortest_path(): 
        gbp, _ = gs.gb.get_platform(gs.map)
        smp, _ = gs.samurai.get_platform(gs.map)
        
        vsteps  = gbp.level - smp.level 
        drc     = (Direction.L if gs.gb.position.x < gs.samurai.position.x 
                   else Direction.R)
        ftr = 1 

        if vsteps >= 0:
            pass
        else:
            ftr = -1 


        def next_level():
            def gen_points(lvl, pos):
                # Get all the points of the next level
                ppnts = pms_to_pnts(get_pms_bylvl(lvl)) 
                pnts = ()
                # Get the closest edge of the possible
                #   platforms to Samurai
                for (a, b) in ppnts:
                    if not (a is None) and not (b is None):
                        dsta = math.dist((a.x, a.y), (pos.x,
                                                      pos.y))

                        dstb = math.dist((b.x, b.y), (pos.x,
                                                      pos.y))
                        if dsta and dstb:
                            if dstb > dsta:
                                pnts += (b,)
                            else:
                                pnts += (a,)

                    elif not (a is None):
                        pnts += (a,)
                    elif not (b is None):
                        pnts += (b,)

                points = ()
                # Filter points to only those that
                #   are in the same direction as
                #   the gold bag(drc)
                for pnt in pnts:
                    if drc_align(pnt, pos, drc):
                        points += (pnt,) 

                else:
                    points = (pnt,)

                return points

            def next_points(lvl, acc):
                points = gen_points(lvl, (acc[-1] if acc != () 
                                          else gs.samurai.position))
                return next_point(lvl, points, acc)

            def next_point(lvl, pnts, acc):
                if lvl == gbp.level:
                    return acc + (pnts[0],)
                elif pnts == ():
                    return None 
                else:
                    fst = pnts[0]
                    return (next_points(lvl + ftr,
                                       acc + (fst,))
                               ,
                            next_point(lvl, pnts[1:], acc))


            return next_points(smp.level, ())

        return next_level()


    path = shortest_path()
    return path


# String -> Generator -> BGR Image, None
# Given video path return a generator that returns
#   the next frame as BGR Image or None when video ends
#
# <Use'python tests.py' to test this function>
#
def frame_gen(path : str):
    stream = cv.VideoCapture(path)

    while stream.isOpened():
        ret, frame = stream.read()
        if ret:
            yield frame[GC_SP[1]:(GC_SP[1] + HEIGHT),
                        GC_SP[0]:(GC_SP[0] + WIDTH)].copy()
        else:
            yield None 

# BGR Image -> None
# Draw given BGR Image and show it up in a window
#   Exit if 'q' key is pressed
#
# <Tested Implicitly>
#
def show_img(img):
    cv.imshow("Game", img)

# BGR Image, GameState, tuple of Action -> None
#   Draw GameState and Actions on given image and show it in a window
#
# <Tested Implicitly>
#
def draw(img, gs, acns):
    if not gs.running:
        return

    TXT_LOC = (250, 450)
    FONT = cv.FONT_HERSHEY_SIMPLEX

    # Obj -> None
    # Draw red rectangles around given Obj on local img variable
    def draw_rect(obj):
        # cv.rectangle(image, top-left, bottom-right, color, thickness)
        mx = obj.size.w // 2
        my = obj.size.h // 2
        cv.rectangle(img, (obj.position.x - mx, obj.position.y - my),
                          (obj.position.x + mx, obj.position.y + my),
                     (0, 0, 255), 3)

    # Samurai -> None
    # Draw given Samurai details as text on local img variable
    def draw_sam(sm):
        # cv.putText(image, text, top-left, font, size, color, thickness)
        #   Font examples: cv.FONT_HERSHEY_SIMPLEX
        nonlocal TXT_LOC
        sz = 0.5
        clr = (0, 255, 0)
        thc = 2
        if sm is None:
            cv.putText(img, "Samurai is Dead", TXT_LOC, FONT, sz, clr, thc)
            return
        cv.putText(img, "Samurai is at ({0}, {1})"
                    .format(sm.position.x, sm.position.y),
                   TXT_LOC, FONT, sz, clr, thc)
        TXT_LOC = (TXT_LOC[0], TXT_LOC[1] + 25)
        cv.putText(img, "Samurai is heading {0}"
                .format("left" if sm.direction == Direction.L else 
                        ("right" if sm.direction == Direction.R else "Unknown")),
                   TXT_LOC, FONT, sz, clr, thc)
        TXT_LOC = (TXT_LOC[0], TXT_LOC[1] + 25)
        cv.putText(img, "Samurai is {0}"
                .format(("Standing" if sm.state == State.STAND else 
            ("In Air" if sm.state == State.JUMP else "Dead"))),
                   TXT_LOC, FONT, sz, clr, thc)

    # Enemy -> None
    # Draw given Enemy details as text on local img variable
    def draw_enm(enm):
        sz = 0.4
        clr = (0, 255, 255)
        thc = 1
        dst = 15
        loc = (enm.position.x - (enm.size.w // 2), 
               enm.position.y - (dst * 5) - (enm.size.h // 4)) 
        cv.putText(img, "position  = ({0}, {1})".format(enm.position.x,
                                                        enm.position.y),
                   loc, FONT, sz, clr, thc)
        loc = (loc[0], loc[1] + dst)
        cv.putText(img, "direction = {0}"
                   .format("left" if enm.direction == Direction.L else 
                       ("right" if enm.direction == Direction.R else "Unknown")), 
                   loc, FONT, sz, clr, thc)
        loc = (loc[0], loc[1] + dst)
        cv.putText(img, "speed     = {0}".format(enm.speed),
                   loc, FONT, sz, clr, thc)
        loc = (loc[0], loc[1] + dst)
        cv.putText(img, "status    = {0}"
                .format(("Standing" if enm.state == State.STAND else 
                        ("In Air" if enm.state == State.JUMP else 
                        ("Dead" if enm.state == State.DEAD else "Flying")))),
                   loc, FONT, sz, clr, thc)

    # tuple of Platform -> None
    # Draw white line over each platform in mp on local img variable
    def draw_map(mp):
        for pm in mp:
            cv.line(img, (pm.location.x, pm.location.y),
                         (pm.location.x + pm.length, pm.location.y),
                    (255, 255, 255), 5)


    if not (gs.samurai is None): 
        draw_rect(gs.samurai)

    draw_sam(gs.samurai)
    if not (gs.gb is None): draw_rect(gs.gb)
    if not (gs.enemies is None):
        for enm in gs.enemies:
            draw_rect(enm)
            draw_enm(enm)

    draw_map(gs.map)
    
    show_img(img)


         

# tuple(BGR Image, BGR Image), GameState -> GameState
# Detect the current GameState from given two consecutive
#   game BGR Images
#
# <Tested Implicitly>
#
def detect(img, gs):
    sm   = fetch_sm(img, gs)
    enms = fetch_enms(img, gs)
    gb   = fetch_gb(img, gs)
    # Replace the oldest enemy with the new one
    onms = gs.old_enms[1:] + (gs.enemies,)
    
    gs = GameState(MAP_1)
    gs.samurai  = sm
    gs.old_enms = onms 
    gs.enemies  = enms
    gs.gb       = gb

    return gs

# BGR Image, Obj class -> tuple of Point
# Find objects that belong to given obj class
#   that appear in given image and return each
#   ones position relative to img
#
#   <Use "python tests.py fobjs_(sam or enms) <img number>" to test>
#
def find_objs(img, obj : Obj):
    # Switch color space to hsv for better differentiation
    hsv  = cv.cvtColor(img, cv.COLOR_BGR2HSV)
    #
    # Find pixels that lie between given lower-upper range
    #   and return threshold image(mask) where pixels of
    #   specified color are white(255) and everything
    #   else is             black(  0)
    #
    mask = cv.inRange(hsv, obj.CR[0], obj.CR[1])
    mask = cv.dilate(mask, None, iterations=2)
    # Find bounding rectangles of each white shape in mask
    cnts = cv.findContours(mask.copy(), cv.RETR_EXTERNAL,
                                        cv.CHAIN_APPROX_SIMPLE)[0]
    # List of cv.Rectangle -> tuple of Point 
    # Convert each rectangle in given list to
    #  Point represeting the center of the rectangle 
    def helper(cs, acc):
        if len(cs) == 0:
            return acc
        else:
            first = cs[0]
            x, y, w, h = cv.boundingRect(first)
            x, y = (x + (w // 2)), (y + (h // 2))

            return helper(cs[1:], acc + (Point(x, y),))

    
    return helper(cnts, ())
    
    

# BGR Image, GameState -> Samurai, None
# Find and collect Samurai info from given BGR Images
#   return None if no enemy was found
#
# <Use "python tests.py fetch_sm <img #>" to test>
#
def fetch_sm(img, gs) -> Samurai:
    smp = find_objs(img, Samurai)
    # Samurai not found
    if smp == (): return None
    smp = smp[0]
    sm = Samurai()
    sm.position = smp
    sm.update_status(img, gs)
    
    return sm 

# tuple(BGR Image, BGR Image), GameState -> tuple of Enemy, None
# Find and collect all Enemy(s) info from given BGR Images
#   return None if no enemy was found
#
# <Use "python tests.py fetch_enms <img #>" to test>
#
def fetch_enms(img, gs):
    brdps = find_objs(img, Bird)
    brgps = find_objs(img, Burger)
    # No enemies found
    if brdps == ():
        if brgps == ():
            return None
        else:
            enms = tuple(map(lambda p: Burger(None, None, 0, (p.x, p.y)), brgps))
    else:
        enms = tuple(map(lambda p: Bird(  None, None, 0, (p.x, p.y)), brdps))
        if brgps == ():
            pass
        else:
            enms += tuple(map(lambda p: Burger(None, None, 0, (p.x, p.y)), brgps))




    
    # tuple of Enemy -> tuple of Enemy
    #  update status of each Enemy in given tuple
    def aux(toe):
        if len(toe) == 0:
            return 
        else:
            toe[0].update_status(img, gs)
            return aux(toe[1:])

    aux(enms)
     
    return enms
    


# BGR Image, GameState -> GoldBag, None
# Find and collect GoldBag info from given BGR Images
#
# <Use "python tests.py fetch_gb <img #>" to test>
#
def fetch_gb(img, gs):
    gbp = find_objs(img, GoldBag)
    # No gold bag found
    if gbp == (): return None
    gbp = gbp[0]
    gb = GoldBag()
    gb.position = gbp
    if gs.gb is None:
        gb.count = 15
        return gb
    else:
        gb.count = gs.gb.count
    
    if gs.gb.position.x == 0 and gs.gb.position.y == 0:
        pass
    # decrease gold bag count if it's position shifted
    #   more than 10 pixels else keep the old count
    elif math.dist((gs.gb.position.x, gs.gb.position.y),
                 (gb.position.x, gb.position.y)) > 10:
        gb.count = gs.gb.count - 1

    return gb



if __name__ == "__main__":
    main()
