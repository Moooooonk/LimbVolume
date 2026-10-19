"""Triangular OBJ validation and translation-stable signed mesh volume."""
from collections import Counter, defaultdict
from dataclasses import dataclass
import math

MAX_VERTICES = 100_000
MAX_FACES = 200_000

@dataclass
class Mesh:
    vertices: list[tuple[float, float, float]]
    faces: list[tuple[int, int, int]]

def sub(a, b):
    return tuple(x-y for x,y in zip(a,b))

def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def parse_obj(text: str) -> Mesh:
    vertices, faces = [], []
    for number, line in enumerate(text.splitlines(), 1):
        if len(line) > 4096:
            raise ValueError(f'OBJ {number}행이 너무 깁니다.')
        bits = line.split('#',1)[0].split()
        if not bits:
            continue
        try:
            if bits[0] == 'v':
                if len(bits) != 4:
                    raise ValueError('정점은 x y z 세 좌표여야 합니다.')
                point = tuple(float(v) for v in bits[1:])
                if not all(math.isfinite(v) and abs(v) <= 1_000_000 for v in point):
                    raise ValueError('정점 좌표 범위를 확인하세요.')
                vertices.append(point)
                if len(vertices) > MAX_VERTICES:
                    raise ValueError('정점 수 제한을 초과했습니다.')
            elif bits[0] == 'f':
                if len(bits) != 4:
                    raise ValueError('삼각형 OBJ만 지원합니다.')
                raw = [int(v.split('/')[0]) for v in bits[1:]]
                if any(v <= 0 for v in raw):
                    raise ValueError('양의 정점 번호를 사용하세요.')
                faces.append(tuple(v-1 for v in raw))
                if len(faces) > MAX_FACES:
                    raise ValueError('삼각형 수 제한을 초과했습니다.')
            elif bits[0] not in {'vn','vt','o','g','s','usemtl','mtllib'}:
                raise ValueError(f'지원하지 않는 OBJ 항목: {bits[0]}')
        except (ValueError, OverflowError) as error:
            raise ValueError(f'OBJ {number}행: {error}') from error
    mesh = Mesh(vertices,faces)
    validate_closed(mesh)
    return mesh

def validate_closed(mesh: Mesh) -> None:
    if len(mesh.vertices) < 4 or len(mesh.faces) < 4:
        raise ValueError('정점과 삼각형이 부족합니다.')
    edges, directed, adjacency = Counter(), Counter(), defaultdict(set)
    seen, used = set(), set()
    for face in mesh.faces:
        if len(set(face)) != 3 or any(i < 0 or i >= len(mesh.vertices) for i in face):
            raise ValueError('삼각형 정점 번호가 잘못되었습니다.')
        key = tuple(sorted(face))
        if key in seen:
            raise ValueError('중복된 삼각형이 있습니다.')
        seen.add(key)
        a,b,c = (mesh.vertices[i] for i in face)
        if dot(cross(sub(b,a), sub(c,a)),cross(sub(b,a),sub(c,a))) <= 1e-16:
            raise ValueError('면적이 0인 삼각형이 있습니다.')
        used.update(face)
        for u,v in zip(face,face[1:]+face[:1]):
            edges[tuple(sorted((u,v)))] += 1
            directed[(u,v)] += 1
            adjacency[u].add(v)
            adjacency[v].add(u)
    if used != set(range(len(mesh.vertices))):
        raise ValueError('면에 연결되지 않은 정점이 있습니다.')
    if any(count != 2 for count in edges.values()):
        raise ValueError('열린 경계 또는 비다양체 모서리가 있습니다.')
    if any(directed[(u,v)] != 1 or directed[(v,u)] != 1 for u,v in edges):
        raise ValueError('삼각형 방향이 일치하지 않습니다.')
    visited, stack = set(), [0]
    while stack:
        node = stack.pop()
        if node in visited: continue
        visited.add(node)
        stack.extend(adjacency[node]-visited)
    if len(visited) != len(mesh.vertices):
        raise ValueError('하나의 연결된 표면을 입력하세요.')
    if signed_volume_mm3(mesh) <= 1e-6:
        raise ValueError('바깥 방향의 폐곡면과 양의 체적을 확인하세요.')

def signed_volume_mm3(mesh: Mesh) -> float:
    # Nearby reference reduces cancellation for a translated object.
    origin = mesh.vertices[0]
    return math.fsum(dot(sub(mesh.vertices[a],origin),cross(sub(mesh.vertices[b],origin),sub(mesh.vertices[c],origin)))/6 for a,b,c in mesh.faces)

def volume_ml(mesh: Mesh) -> float:
    return signed_volume_mm3(mesh)/1000.0
