import { AudioLines, BadgeDollarSign, Bot, BookOpen, Brain, Clapperboard, Code2, Cpu, Database, FileText, Flame, ImageIcon, MessagesSquare, Rocket, Shapes, Sparkles, TrendingUp, Wrench, type LucideIcon } from "lucide-react";

export const SECTOR_ICON: Record<string, LucideIcon> = {
  llm: Brain, image: ImageIcon, video: Clapperboard, audio: AudioLines, code: Code2, agents: Bot,
  robotics: Cpu, datasets: Database, research: FileText, tools: Wrench, other: Shapes,
};
export const EVENT_ICON: Record<string, LucideIcon> = {
  release: Rocket, trend: TrendingUp, listing: Sparkles, mention: MessagesSquare, paper: BookOpen, price: BadgeDollarSign,
};
export const BOARD_ICON: Record<string, LucideIcon> = { top: Flame, gainers: TrendingUp, new: Sparkles, talked: MessagesSquare };

export function SectorIcon({ sector, size = 14 }: { sector: string; size?: number }) {
  const I = SECTOR_ICON[sector] ?? Shapes;
  return <I size={size} aria-hidden strokeWidth={1.75} />;
}
