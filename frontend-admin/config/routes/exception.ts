export default [403, 404, 500].map((status) => ({
  path: `/exception/${status}`,
  component: `./exception/${status}`,
  layout: false,
}));

export const notFound = {
  path: '/*',
  layout: false,
  component: './exception/404',
};
