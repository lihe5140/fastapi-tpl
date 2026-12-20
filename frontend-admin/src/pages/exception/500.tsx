import ExceptionResult from '@/components/ExceptionResult';

export default function ServerError() {
  return <ExceptionResult status="500" />;
}
