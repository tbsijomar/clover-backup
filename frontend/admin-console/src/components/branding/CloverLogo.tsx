import CloverLogoImage from "@/assets/clover-icon-nobg.png";
import { cn } from "@/lib/utils";

const sizeClasses = {
  sm: "h-6 w-6",
  md: "h-8 w-8",
  lg: "h-12 w-12",
  xl: "h-16 w-16",
} as const;

type CloverLogoProps = {
  size?: keyof typeof sizeClasses;
  className?: string;
};

export function CloverLogo({ size = "md", className }: CloverLogoProps) {
  return (
    <img
      src={CloverLogoImage}
      alt="Clover logo"
      className={cn("object-contain", sizeClasses[size], className)}
    />
  );
}
