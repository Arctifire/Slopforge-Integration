import math

def subtract(v1, v2):
    return [v1[i] - v2[i] for i in range(3)]

def length(v):
    return math.sqrt(sum(coord ** 2 for coord in v))

def normalize(v):
    l = length(v)
    if l == 0:
        return [0.0, 0.0, 0.0]
    return [coord / l for coord in v]

def dot(v1, v2):
    return sum(v1[i] * v2[i] for i in range(3))

def cross(v1, v2):
    return [
        v1[1]*v2[2] - v1[2]*v2[1],
        v1[2]*v2[0] - v1[0]*v2[2],
        v1[0]*v2[1] - v1[1]*v2[0]
    ]

def cross_normalize(v1, v2):
    c = cross(v1, v2)
    return normalize(c)

def quaternion_from_rotation_matrix(m):
    trace = m[0][0] + m[1][1] + m[2][2]
    if trace > 0:
        s = 0.5 / math.sqrt(trace + 1.0)
        w = 0.25 / s
        x = (m[2][1] - m[1][2]) * s
        y = (m[0][2] - m[2][0]) * s
        z = (m[1][0] - m[0][1]) * s
    else:
        if m[0][0] > m[1][1] and m[0][0] > m[2][2]:
            s = 2.0 * math.sqrt(1.0 + m[0][0] - m[1][1] - m[2][2])
            w = (m[2][1] - m[1][2]) / s
            x = 0.25 * s
            y = (m[0][1] + m[1][0]) / s
            z = (m[0][2] + m[2][0]) / s
        elif m[1][1] > m[2][2]:
            s = 2.0 * math.sqrt(1.0 + m[1][1] - m[0][0] - m[2][2])
            w = (m[0][2] - m[2][0]) / s
            x = (m[0][1] + m[1][0]) / s
            y = 0.25 * s
            z = (m[1][2] + m[2][1]) / s
        else:
            s = 2.0 * math.sqrt(1.0 + m[2][2] - m[0][0] - m[1][1])
            w = (m[1][0] - m[0][1]) / s
            x = (m[0][2] + m[2][0]) / s
            y = (m[1][2] + m[2][1]) / s
            z = 0.25 * s
    return [x, y, z, w]

def build_rotation_matrix(forward, up):
    f = normalize(forward)
    u = normalize(up)
    r = cross(u, f)
    r = normalize(r)
    u = cross(f, r)
    return [
        [r[0], u[0], f[0]],
        [r[1], u[1], f[1]],
        [r[2], u[2], f[2]],
    ]

def find_longest_side_and_apex(A, B, C):
    # Compute lengths
    AB = length(subtract(B, A))
    BC = length(subtract(C, B))
    CA = length(subtract(A, C))

    # Find longest side and apex opposite it
    if AB >= BC and AB >= CA:
        apex = C
        v1 = A
        v2 = B
    elif BC >= AB and BC >= CA:
        apex = A
        v1 = B
        v2 = C
    else:
        apex = B
        v1 = A
        v2 = C
    return apex, v1, v2

def quaternion_pointing_at_apex_longest_side(A, B, C):
    apex, v1, v2 = find_longest_side_and_apex(A, B, C)

    AB = subtract(v1, apex)
    AC = subtract(v2, apex)

    AB = normalize(AB)
    AC = normalize(AC)

    forward = normalize([AB[i] + AC[i] for i in range(3)])
    normal = cross_normalize(AB, AC)

    rot_matrix = build_rotation_matrix(forward, normal)
    quat = quaternion_from_rotation_matrix(rot_matrix)

    return quat, apex

# Example usage:
A = [0.550849795,10.2857914,0.77461642]
B = [0.550849795,10.0831966,0.77461642]
C = [-0.31743899,9.53980637,-0.791929603]

quat, apex = quaternion_pointing_at_apex_longest_side(A, B, C)
print(f"Apex (opposite longest side): {apex}")
print("Quaternion (x, y, z, w):", quat)