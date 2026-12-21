import {
  cloneElement,
  type ReactElement,
  useEffect,
  useRef,
  useState,
} from 'react';

// 菜单加载或折叠会改变卡片宽度，但不会触发 window.resize。
export default function ChartFrame({
  children,
}: {
  children: ReactElement<{ width?: number; autoFit?: boolean; height: number }>;
}) {
  const frame = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(0);
  useEffect(() => {
    const observer = new ResizeObserver(([entry]) =>
      setWidth(Math.floor(entry.contentRect.width)),
    );
    if (frame.current) observer.observe(frame.current);
    return () => observer.disconnect();
  }, []);
  return (
    <div
      ref={frame}
      style={{
        width: '100%',
        height: children.props.height,
        overflow: 'hidden',
      }}
    >
      {width > 0 && cloneElement(children, { width, autoFit: false })}
    </div>
  );
}
