"use client";

import { Canvas, useFrame } from "@react-three/fiber";
import { Float, RoundedBox } from "@react-three/drei";
import { useMemo, useRef } from "react";
import type { Group } from "three";

function Coin({ position, scale = 1 }: { position: [number, number, number]; scale?: number }) {
  return (
    <Float speed={1.4} rotationIntensity={1.1} floatIntensity={1.3}>
      <mesh position={position} scale={scale} rotation={[Math.PI / 2.6, 0.3, 0]}>
        <cylinderGeometry args={[0.42, 0.42, 0.1, 48]} />
        <meshStandardMaterial color="#D6B45B" metalness={0.85} roughness={0.25} emissive="#7a5a12" emissiveIntensity={0.25} />
      </mesh>
    </Float>
  );
}

function Gem({ position, color }: { position: [number, number, number]; color: string }) {
  return (
    <Float speed={1.1} rotationIntensity={0.8} floatIntensity={1.1}>
      <mesh position={position}>
        <icosahedronGeometry args={[0.34, 0]} />
        <meshStandardMaterial color={color} metalness={0.4} roughness={0.2} />
      </mesh>
    </Float>
  );
}

function Emblem() {
  const group = useRef<Group>(null);
  useFrame((state) => {
    if (group.current) {
      group.current.rotation.y = state.clock.elapsedTime * 0.25;
    }
  });

  const coins = useMemo<[number, number, number][]>(
    () => [
      [-1.9, 0.7, 0.4],
      [1.9, -0.5, 0.2],
      [-1.5, -1.0, -0.3],
      [1.5, 1.1, -0.2],
      [0, 1.8, -0.6],
    ],
    [],
  );

  return (
    <group ref={group}>
      <Float speed={1.2} rotationIntensity={0.35} floatIntensity={0.9}>
        <RoundedBox args={[1.6, 1.6, 1.6]} radius={0.16} smoothness={5} rotation={[0.5, 0.7, 0.1]}>
          <meshStandardMaterial color="#0b5d45" metalness={0.55} roughness={0.25} />
        </RoundedBox>
        <RoundedBox args={[1.05, 1.05, 1.05]} radius={0.12} smoothness={5} rotation={[0.5, 0.7, 0.1]}>
          <meshStandardMaterial color="#072a20" metalness={0.6} roughness={0.3} />
        </RoundedBox>
      </Float>

      <mesh rotation={[Math.PI / 2.2, 0, 0.3]}>
        <torusGeometry args={[2.1, 0.045, 24, 120]} />
        <meshStandardMaterial color="#D6B45B" metalness={0.9} roughness={0.2} emissive="#8a6a1a" emissiveIntensity={0.3} />
      </mesh>

      {coins.map((position, index) => (
        <Coin key={index} position={position} scale={index % 2 === 0 ? 1 : 0.8} />
      ))}
      <Gem position={[-2.3, -0.7, -0.4]} color="#7cbb98" />
      <Gem position={[2.4, 0.5, -0.5]} color="#aed7bf" />
    </group>
  );
}

export default function HeroScene() {
  return (
    <Canvas camera={{ position: [0, 0, 6.4], fov: 42 }} dpr={[1, 1.8]} gl={{ antialias: true, alpha: true }}>
      <ambientLight intensity={0.55} />
      <directionalLight position={[4, 6, 5]} intensity={1.7} color="#fff4d6" />
      <directionalLight position={[-5, -3, -4]} intensity={0.7} color="#7cbb98" />
      <pointLight position={[0, 0, 4]} intensity={0.5} color="#D6B45B" />
      <Emblem />
    </Canvas>
  );
}
