"""The project's original seating algorithm, copied unchanged for comparison."""
from collections import defaultdict


class Seat:
    def __init__(self, seat_id, room, r, c):
        self.seat_id, self.room, self.r, self.c = seat_id, room, r, c


def group_students(students):
    groups = defaultdict(list)

    for s in students:
        key = f"{s.branch}_Y{s.year}"
        groups[key].append(s)

    for k in groups:
        groups[k].sort(key=lambda x: x.roll)

    return groups


def generate_seating(groups, exams_for_branch, rooms):

    sorted_branches = sorted(
        groups.keys(), key=lambda b: len(groups[b]), reverse=True
    )

    next_index = {br: 0 for br in sorted_branches}
    assigns = {}
    seats = []
    seat_map = {}

    def rotated_branches(branches, shift):
        if not branches:
            return branches
        shift %= len(branches)
        return branches[shift:] + branches[:shift]

    for room in rooms:
        room_no = room["room_no"]
        rows = room["rows"]
        cols = room["cols"]
        room_id = f"R{room_no}"

        for c in range(cols):
            for r in range(rows):

                seat_id = f"{room_id}-{r}-{c}"
                seat_obj = Seat(seat_id, room_id, r, c)
                seats.append(seat_obj)

                left_key = (room_id, r, c - 1)
                front_key = (room_id, r - 1, c)
                diag_left_key = (room_id, r - 1, c - 1)
                diag_right_key = (room_id, r - 1, c + 1)

                active_branches = [
                    br for br in sorted_branches
                    if next_index[br] < len(groups[br])
                ]

                if not active_branches:
                    continue

                active_count = len(active_branches)

                # 🔥 4 BRANCH GRID LOGIC
                if active_count == 4:
                    b1, b2, b3, b4 = active_branches[:4]

                    if r % 2 == 0 and c % 2 == 0:
                        chosen_branch = b1
                    elif r % 2 == 0:
                        chosen_branch = b3
                    elif c % 2 == 0:
                        chosen_branch = b2
                    else:
                        chosen_branch = b4

                    if next_index[chosen_branch] < len(groups[chosen_branch]):
                        stu = groups[chosen_branch][next_index[chosen_branch]]
                        stu.subject = exams_for_branch.get(chosen_branch, "")

                        assigns[stu.roll] = seat_obj
                        seat_map[(room_id, r, c)] = stu
                        next_index[chosen_branch] += 1

                    continue

                # 🔥 NORMAL LOGIC
                branch_try_order = rotated_branches(active_branches, c)

                for try_branch in branch_try_order:
                    if next_index[try_branch] >= len(groups[try_branch]):
                        continue

                    stu = groups[try_branch][next_index[try_branch]]
                    stu.subject = exams_for_branch.get(try_branch, "")

                    if active_count in (2, 3):
                        if left_key in seat_map and seat_map[left_key].branch == stu.branch:
                            continue
                        if front_key in seat_map and seat_map[front_key].branch == stu.branch:
                            continue

                    elif active_count >= 5:
                        if left_key in seat_map and seat_map[left_key].branch == stu.branch:
                            continue
                        if front_key in seat_map and seat_map[front_key].branch == stu.branch:
                            continue
                        if diag_left_key in seat_map and seat_map[diag_left_key].branch == stu.branch:
                            continue
                        if diag_right_key in seat_map and seat_map[diag_right_key].branch == stu.branch:
                            continue

                    assigns[stu.roll] = seat_obj
                    seat_map[(room_id, r, c)] = stu
                    next_index[try_branch] += 1
                    break

    return assigns, seats
