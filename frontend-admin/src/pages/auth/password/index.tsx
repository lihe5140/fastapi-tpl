import AdminPageContainer from '@/components/AdminPageContainer';
import ChangePasswordForm from '../components/ChangePasswordForm';

export default function Password() {
  return (
    <AdminPageContainer title="修改本人密码">
      <ChangePasswordForm />
    </AdminPageContainer>
  );
}
